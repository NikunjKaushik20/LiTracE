"""Finding-confidence scoring.

Ported from D:\\Trace-API\\api\\scorer.py's Beta-Binomial LCB math
(compute_lcb), reframed from "is this provider reliable" to "does this
finding still hold, given how later papers have cited it."
"""
import scipy.stats
from pydantic import BaseModel

from core.concurrency import parallel_map
from core.llm_client import structured_completion
from core.s2_client import get_citing_contexts, raw_citations_to_contexts
from core.schemas import CitationContext, CitationStance, ConfidenceScore, Finding


# --- ported verbatim from Trace-API/api/scorer.py::compute_lcb -------------
def compute_lcb(successes: int, failures: int) -> float:
    alpha = 1 + successes
    beta_param = 3 + failures
    return float(scipy.stats.beta.ppf(0.05, alpha, beta_param))


def _label(lcb: float, evidence_count: int) -> str:
    if evidence_count == 0:
        return "insufficient-evidence"
    if lcb > 0.7:
        return "high"
    if lcb > 0.4:
        return "moderate"
    return "low"


class _StanceResult(BaseModel):
    stance: CitationStance
    reason: str


def classify_stance(finding: Finding, context_sentence: str) -> CitationStance:
    result = structured_completion(
        system=(
            "You classify whether a citing sentence supports, contradicts, or merely "
            "mentions (neutral) a specific finding. Be conservative: only 'contradict' "
            "if the citing sentence explicitly disputes, fails to replicate, or reports "
            "an opposing result. Only 'support' if it explicitly confirms/extends the "
            "finding. Otherwise 'neutral'."
        ),
        user=(
            f"Finding: {finding.statement}\n\n"
            f"Citing sentence: {context_sentence}\n\n"
            "Classify the citing sentence's stance toward the finding."
        ),
        response_model=_StanceResult,
        temperature=0.0,
    )
    return result.stance


def score_finding(finding: Finding, source_paper_id: str, max_citations: int = 15) -> ConfidenceScore:
    # max_citations must be high enough that consensus_shift.py's CUSUM has a
    # chance to fire at all: with CUSUM_H=4.0, CUSUM_K=0.25, a contradicting
    # citation contributes +0.65/event, so it takes ~7 net-contradicting
    # citations in a row to cross threshold. At the old cap of 6 total
    # citations (of ANY stance), that was mathematically impossible — verified
    # by direct test, not just "never observed it fire." 15 doesn't guarantee
    # a real shift gets caught (most findings won't have that many citations,
    # let alone that many contradicting ones — which is fine, it should be a
    # rare signal) but it stops the mechanism from being structurally dead.
    try:
        raw_citations = get_citing_contexts(source_paper_id, limit=max_citations)
    except Exception:
        # S2 unavailable/rate-limited for this lookup: this must still return a
        # valid ConfidenceScore ("insufficient-evidence" is the honest label),
        # not raise — an uncaught exception here silently vanishes the whole
        # finding's confidence data from the report with zero indication why
        # (parallel_map's outer catch swallows it without even a log line).
        # Verified by direct test on Brainwave's copy of this module: a full
        # 18-paper run once did exactly this.
        raw_citations = []
    flat_contexts = raw_citations_to_contexts(source_paper_id, raw_citations)

    def _classify(item: tuple[str, int | None, str]) -> CitationContext:
        citing_id, citing_year, sentence = item
        return CitationContext(
            citing_paper_id=citing_id,
            citing_paper_year=citing_year,
            context_sentence=sentence,
            stance=classify_stance(finding, sentence),
        )

    results = parallel_map(_classify, flat_contexts, max_workers=6)
    contexts: list[CitationContext] = [c for c in results if c is not None]

    successes = sum(1 for c in contexts if c.stance == CitationStance.SUPPORT)
    failures = sum(1 for c in contexts if c.stance == CitationStance.CONTRADICT)
    lcb = compute_lcb(successes, failures)

    return ConfidenceScore(
        finding_id=finding.finding_id,
        successes=successes,
        failures=failures,
        lcb=lcb,
        label=_label(lcb, len(contexts)),
        citation_contexts=contexts,
    )


def score_findings(findings: list[Finding], max_workers: int = 6) -> list[ConfidenceScore]:
    def _score(finding: Finding) -> ConfidenceScore:
        return score_finding(finding, finding.paper_id)

    results = parallel_map(_score, findings, max_workers=max_workers)
    return [r for r in results if r is not None]
