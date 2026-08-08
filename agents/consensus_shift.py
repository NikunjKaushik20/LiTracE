"""Consensus-shift detection: does a finding's support erode over time?

Ported from D:\\Trace-API\\api\\detection.py's EMA + Page's CUSUM
change-point detector, reframed from "provider default rate over jobs" to
"contradiction rate over a finding's citation history, ordered by
citing-paper year."

NOTE: validate on known, pre-checked examples before relying on this in a
live demo on an arbitrary topic — real citation timelines are noisy and a
clean shift is not guaranteed to appear for every finding.
"""
from dataclasses import dataclass

from core.schemas import CitationStance, ConfidenceScore, ConsensusShift

# --- ported verbatim from Trace-API/api/detection.py ------------------------
EMA_ALPHA = 0.3
CUSUM_MU_0 = 0.1
CUSUM_K = 0.25
CUSUM_H = 4.0


@dataclass
class CUSUMState:
    state: float = 0.0
    fired: bool = False


def update_ema_default_rate(default_flag: int, prev_ema: float) -> float:
    return EMA_ALPHA * default_flag + (1 - EMA_ALPHA) * prev_ema


def update_cusum(default_flag: int, prev_state: float) -> CUSUMState:
    increment = default_flag - CUSUM_MU_0 - CUSUM_K
    new_state = max(0.0, prev_state + increment)
    fired = new_state >= CUSUM_H
    if fired:
        new_state = 0.0
    return CUSUMState(state=new_state, fired=fired)


# --- reframed driver ---------------------------------------------------------

def detect_consensus_shift(score: ConfidenceScore) -> ConsensusShift:
    """Order citation contexts by year and run CUSUM over the contradiction flag."""
    dated = [c for c in score.citation_contexts if c.citing_paper_year is not None]
    dated.sort(key=lambda c: c.citing_paper_year)

    if len(dated) < 4:
        return ConsensusShift(
            finding_id=score.finding_id,
            shift_detected=False,
            shift_year=None,
            narrative="Not enough dated citations to assess a shift over time.",
        )

    ema = 0.0
    cusum_state = 0.0
    shift_year: int | None = None

    for ctx in dated:
        flag = 1 if ctx.stance == CitationStance.CONTRADICT else 0
        ema = update_ema_default_rate(flag, ema)
        result = update_cusum(flag, cusum_state)
        cusum_state = result.state
        if result.fired and shift_year is None:
            shift_year = ctx.citing_paper_year

    if shift_year is not None:
        narrative = (
            f"Contradicting citations accumulated past the change-point threshold "
            f"around {shift_year} — this finding's support appears to have eroded "
            f"since then."
        )
    else:
        narrative = "No sustained shift toward contradiction detected in the citation timeline."

    return ConsensusShift(
        finding_id=score.finding_id,
        shift_detected=shift_year is not None,
        shift_year=shift_year,
        narrative=narrative,
    )
