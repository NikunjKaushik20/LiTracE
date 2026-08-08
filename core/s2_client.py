"""Semantic Scholar Academic Graph API client.

Free tier, no key required for light use, but the unauthenticated pool is a
shared ~1 request/second budget across ALL unauthenticated callers globally
— it saturates fast if our own pipeline fires several requests in parallel
(e.g. confidence scoring across many findings). A process-wide throttle
below serializes our own requests to stay under that budget; set
SEMANTIC_SCHOLAR_API_KEY in .env to raise limits and shorten the throttle.
Docs: https://api.semanticscholar.org/api-docs/graph
"""
import threading
import time

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from .config import settings
from .schemas import CitationContext, CitationStance, Paper

BASE_URL = "https://api.semanticscholar.org/graph/v1"

SEARCH_FIELDS = "title,abstract,authors,year,venue,citationCount,externalIds,url"
CITATION_FIELDS = "contexts,intents,title,year,externalIds"


class RateLimited(Exception):
    pass


_throttle_lock = threading.Lock()
_last_request_at = 0.0


def _throttle() -> None:
    """Serialize our own requests so parallel callers don't blow the shared budget."""
    global _last_request_at
    min_interval = 0.15 if settings.semantic_scholar_api_key else 1.1
    with _throttle_lock:
        wait = _last_request_at + min_interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_request_at = time.monotonic()


def _headers() -> dict:
    if settings.semantic_scholar_api_key:
        return {"x-api-key": settings.semantic_scholar_api_key}
    return {}


def _paper_from_raw(raw: dict) -> Paper:
    external_ids = raw.get("externalIds") or {}
    return Paper(
        paper_id=raw.get("paperId", ""),
        title=raw.get("title") or "Untitled",
        authors=[a.get("name", "") for a in (raw.get("authors") or [])],
        year=raw.get("year"),
        venue=raw.get("venue") or None,
        abstract=raw.get("abstract") or None,
        url=raw.get("url") or None,
        citation_count=raw.get("citationCount"),
        arxiv_id=external_ids.get("ArXiv"),
    )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=10),
    retry=retry_if_exception_type(RateLimited),
)
def search_papers(query: str, limit: int = 10) -> list[Paper]:
    _throttle()
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            f"{BASE_URL}/paper/search",
            params={"query": query, "limit": limit, "fields": SEARCH_FIELDS},
            headers=_headers(),
        )
        if resp.status_code == 429:
            raise RateLimited(resp.text)
        resp.raise_for_status()
        data = resp.json()
    return [_paper_from_raw(r) for r in data.get("data", []) if r.get("title")]


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=10),
    retry=retry_if_exception_type(RateLimited),
)
def get_citing_contexts(paper_id: str, limit: int = 20) -> list[dict]:
    """Return raw citing-paper records with `contexts` (citing sentences) where available."""
    _throttle()
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            f"{BASE_URL}/paper/{paper_id}/citations",
            params={"fields": CITATION_FIELDS, "limit": limit},
            headers=_headers(),
        )
        if resp.status_code == 429:
            raise RateLimited(resp.text)
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        data = resp.json()
    return data.get("data", [])


def raw_citations_to_contexts(paper_id: str, raw_citations: list[dict]) -> list[tuple[str, int | None, str]]:
    """Flatten raw citation records into (citing_paper_id, citing_year, context_sentence) tuples.

    One tuple per available context sentence (a citing paper may cite the same
    source in multiple places). Classification into support/contradict/neutral
    happens downstream via the LLM (S2's `intents` are background/method/result,
    not stance).
    """
    out = []
    for rec in raw_citations:
        citing = rec.get("citingPaper") or {}
        citing_id = citing.get("paperId", "")
        citing_year = citing.get("year")
        contexts = rec.get("contexts") or []
        for ctx in contexts:
            out.append((citing_id, citing_year, ctx))
        if not contexts and citing.get("title"):
            # No context sentence available — still record the citation exists.
            out.append((citing_id, citing_year, f"(cites without extractable context; title: {citing.get('title')})"))
    return out
