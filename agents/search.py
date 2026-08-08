"""Stage 1: retrieve papers for a chosen research direction.

Semantic Scholar's unauthenticated tier shares a single ~1 req/s budget
across every unauthenticated caller of the API globally — under load it can
stay saturated for a while regardless of how politely we throttle our own
requests. Set SEMANTIC_SCHOLAR_API_KEY in .env (free, instant, via
https://www.semanticscholar.org/product/api#api-key-form) for reliable
results — this is worth doing before relying on this live for a demo.
arXiv has no such shared-pool limit and is queried unconditionally as a
resilient fallback so a saturated S2 pool doesn't zero out the whole run.
"""
import numpy as np

from core import arxiv_client, s2_client
from core.llm_client import embed_texts
from core.schemas import Paper, ResearchDirection


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom else 0.0


def _rank_by_relevance(papers: list[Paper], direction: ResearchDirection, keep: int) -> list[Paper]:
    """Keyword search on broad terms (e.g. 'anomaly detection') pulls in tangential
    hits from unrelated subfields. Rank by embedding similarity to the direction's
    own title+description instead of raw citation count, so off-topic matches sink
    rather than riding a high citation count into the extraction stage."""
    if len(papers) <= keep:
        return papers

    query_text = f"{direction.title}. {direction.description}"
    doc_texts = [f"{p.title}. {p.abstract or ''}"[:2000] for p in papers]

    try:
        vectors = embed_texts([query_text] + doc_texts)
    except Exception:
        # Embedding failed — fall back to the previous heuristic rather than crash.
        papers.sort(key=lambda p: (p.abstract is not None, p.citation_count or 0), reverse=True)
        return papers[:keep]

    query_vec = np.array(vectors[0])
    scored = [
        (p, _cosine(query_vec, np.array(v)))
        for p, v in zip(papers, vectors[1:])
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [p for p, _ in scored[:keep]]


def search_literature(direction: ResearchDirection, limit_per_query: int = 6, max_total: int = 20) -> list[Paper]:
    seen_titles: set[str] = set()
    papers: list[Paper] = []
    overfetch_cap = max_total * 2  # cast a wider net than we keep, so relevance ranking has something to select from

    for query in direction.search_queries:
        s2_hits = 0
        try:
            for p in s2_client.search_papers(query, limit=limit_per_query):
                key = p.title.strip().lower()
                if key not in seen_titles:
                    seen_titles.add(key)
                    papers.append(p)
                    s2_hits += 1
        except Exception:
            pass

        if len(papers) >= overfetch_cap:
            break

        # If S2 came back empty (likely rate-limited), lean harder on arXiv for this query.
        arxiv_limit = limit_per_query if s2_hits == 0 else max(3, limit_per_query // 2)
        try:
            for p in arxiv_client.search_papers(query, limit=arxiv_limit):
                key = p.title.strip().lower()
                if key not in seen_titles:
                    seen_titles.add(key)
                    papers.append(p)
        except Exception:
            pass

    papers = [p for p in papers if p.abstract]  # extraction needs an abstract; drop papers without one
    return _rank_by_relevance(papers, direction, keep=max_total)
