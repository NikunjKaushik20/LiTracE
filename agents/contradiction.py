"""Stage: cross-paper contradiction detection.

Two-stage: (1) embed findings and greedily cluster by cosine similarity so
findings addressing the same underlying question end up together — this
keeps the expensive LLM comparison pass to O(cluster size) instead of O(n^2)
over every finding pair; (2) within each multi-paper cluster, ask the LLM to
identify genuine disagreement, always anchored to the original quotes.
"""
import numpy as np
from pydantic import BaseModel

from core.concurrency import parallel_map
from core.llm_client import embed_texts, structured_completion
from core.schemas import Contradiction, Finding

SIMILARITY_THRESHOLD = 0.82


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def cluster_findings(findings: list[Finding]) -> list[list[Finding]]:
    if not findings:
        return []

    try:
        vectors = embed_texts([f.statement for f in findings])
    except Exception:
        # Embeddings API down/erroring: degrade to "no clusters found" rather than
        # taking down the whole pipeline run over a non-essential enrichment step.
        return [[f] for f in findings]
    vectors = [np.array(v) for v in vectors]

    clusters: list[list[int]] = []
    centroids: list[np.ndarray] = []

    for i, vec in enumerate(vectors):
        best_cluster, best_sim = None, 0.0
        for c_idx, centroid in enumerate(centroids):
            sim = _cosine(vec, centroid)
            if sim > best_sim:
                best_sim, best_cluster = sim, c_idx
        if best_cluster is not None and best_sim >= SIMILARITY_THRESHOLD:
            clusters[best_cluster].append(i)
            member_vecs = [vectors[j] for j in clusters[best_cluster]]
            centroids[best_cluster] = np.mean(member_vecs, axis=0)
        else:
            clusters.append([i])
            centroids.append(vec)

    return [[findings[i] for i in cluster] for cluster in clusters]


class _ContradictionCheck(BaseModel):
    contradiction_found: bool
    explanation: str
    confidence: str  # high / moderate / low


def _check_pair(a: Finding, b: Finding) -> Contradiction | None:
    if a.paper_id == b.paper_id:
        return None  # same source, not a cross-paper contradiction

    check = structured_completion(
        system=(
            "You compare two findings from different papers that were flagged as "
            "addressing a similar question. Determine if they genuinely disagree "
            "(different conclusions about the same underlying question) as opposed to "
            "merely being differently worded, about different populations/conditions, "
            "or complementary. Be conservative — different scope is not a contradiction."
        ),
        user=(
            f"Finding A (from {a.paper_id}): {a.statement}\nQuote A: {a.quote}\n\n"
            f"Finding B (from {b.paper_id}): {b.statement}\nQuote B: {b.quote}\n\n"
            "Do these genuinely contradict each other?"
        ),
        response_model=_ContradictionCheck,
        temperature=0.0,
    )
    if not check.contradiction_found:
        return None
    return Contradiction(
        finding_a_id=a.finding_id,
        finding_b_id=b.finding_id,
        explanation=check.explanation,
        evidence_a=a.quote,
        evidence_b=b.quote,
        confidence=check.confidence,
    )


def detect_contradictions(findings: list[Finding]) -> list[Contradiction]:
    clusters = cluster_findings(findings)

    pairs: list[tuple[Finding, Finding]] = []
    for cluster in clusters:
        if len(cluster) < 2:
            continue
        for i in range(len(cluster)):
            for j in range(i + 1, len(cluster)):
                pairs.append((cluster[i], cluster[j]))

    results = parallel_map(lambda pair: _check_pair(*pair), pairs, max_workers=6)
    return [r for r in results if r is not None]
