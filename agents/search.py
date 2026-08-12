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
from pydantic import BaseModel, Field

from core import arxiv_client, s2_client
from core.llm_client import embed_texts, structured_completion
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


class _RelevanceFilter(BaseModel):
    relevant_paper_ids: list[str] = Field(
        description="paper_ids that are meaningfully on-topic for this direction — genuinely "
        "informative for related work, not just superficially similar vocabulary"
    )


def _filter_relevance(papers: list[Paper], direction: ResearchDirection) -> list[Paper]:
    """Embedding similarity alone doesn't reliably separate genuinely on-topic
    papers from ones that only share generic surface vocabulary ('multi-agent',
    'reputation', 'Bayesian') with a different subject — verified empirically:
    a reputation-in-evolutionary-game-theory paper scored HIGHER by cosine
    similarity than several papers a domain expert would call clearly more
    relevant. An LLM that actually reads title+abstract, the way a human
    reviewer would before citing something, catches this; a numeric cutoff
    doesn't. Deliberately allowed to return fewer than it was given — for a
    niche topic, a tight short list beats a padded one with hedged prose
    explaining why half the citations don't really fit."""
    if not papers:
        return papers

    listing = "\n".join(f"- [{p.paper_id}] {p.title}: {(p.abstract or '')[:220]}" for p in papers)
    try:
        result = structured_completion(
            system=(
                "You are screening retrieved papers for relevance to a specific research "
                "direction, the way a domain expert would before citing them in a Related Work "
                "section. Keep a paper only if its actual subject matter — not just surface "
                "vocabulary overlap — meaningfully informs this direction: a shared problem, a "
                "directly transferable finding, or a method applied to a closely related domain. "
                "Drop papers that only share generic terms (e.g. 'multi-agent', 'Bayesian', "
                "'reputation') with a genuinely different subject (e.g. quantum computing, an "
                "unrelated recommender system, an unrelated MCMC sampler) even if the paper is "
                "well-cited or looks technically similar. Critically: a shared TECHNIQUE alone "
                "(e.g. both use reinforcement learning, both use Bayesian inference, both study "
                "'manipulation' in some unrelated sense) is NOT sufficient if the paper's actual "
                "application domain is unrelated — a reinforcement-learning paper about "
                "first-person-shooter game AI does not become relevant to a trust/reputation "
                "direction just because both involve RL; a disinformation-in-Wikipedia paper does "
                "not become relevant to marketplace fraud just because both involve 'manipulation'. "
                "Ask: would a specialist in THIS direction's actual field cite this paper, or only "
                "someone doing a generic literature-mining keyword match? It is fine to return a "
                "short list — do not pad to reach a target count."
            ),
            user=f"Direction: {direction.title}\n{direction.description}\n\nCandidate papers:\n{listing}",
            response_model=_RelevanceFilter,
            temperature=0.0,
        )
    except Exception:
        return papers  # filtering is a quality gate, not a hard dependency — degrade to unfiltered

    keep_ids = set(result.relevant_paper_ids)
    filtered = [p for p in papers if p.paper_id in keep_ids]
    return filtered if filtered else papers  # never silently return zero papers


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
    ranked = _rank_by_relevance(papers, direction, keep=max_total)
    return _filter_relevance(ranked, direction)
