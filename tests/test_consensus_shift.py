"""Unit tests for the CUSUM change-point detector (ported from Trace-API's
detection.py). Pure state-machine math plus a scenario-based true-positive /
negative-control pair for detect_consensus_shift — no API calls."""
from agents.consensus_shift import CUSUM_H, detect_consensus_shift, update_cusum
from core.schemas import CitationContext, CitationStance, ConfidenceScore


def _dated_context(year: int, stance: CitationStance) -> CitationContext:
    return CitationContext(
        citing_paper_id=f"paper-{year}",
        citing_paper_year=year,
        context_sentence="...",
        stance=stance,
    )


def test_update_cusum_never_fires_on_all_support():
    state = 0.0
    for _ in range(20):
        result = update_cusum(default_flag=0, prev_state=state)
        state = result.state
        assert not result.fired


def test_update_cusum_fires_within_expected_run_length():
    # With CUSUM_K=0.25, CUSUM_MU_0=0.1, each contradicting event contributes
    # +0.65 to the state; firing requires state >= CUSUM_H=4.0, i.e. ~7
    # consecutive contradicting citations. Verify it fires by the 8th and
    # not earlier than the 6th (would indicate the threshold math broke).
    state = 0.0
    fired_at = None
    for i in range(1, 9):
        result = update_cusum(default_flag=1, prev_state=state)
        state = result.state
        if result.fired and fired_at is None:
            fired_at = i
    assert fired_at is not None
    assert 6 <= fired_at <= 8


def test_detect_consensus_shift_true_positive():
    # 3 early supporting citations, then 8 consecutive contradicting ones —
    # this is the same shape as the real true-positive case validated earlier
    # this session (intermittent fasting / LDL cholesterol).
    contexts = [_dated_context(2015 + i, CitationStance.SUPPORT) for i in range(3)]
    contexts += [_dated_context(2019 + i, CitationStance.CONTRADICT) for i in range(8)]
    score = ConfidenceScore(
        finding_id="f1", successes=3, failures=8, lcb=0.1, label="low",
        citation_contexts=contexts,
    )
    result = detect_consensus_shift(score)
    assert result.shift_detected is True
    assert result.shift_year is not None
    assert result.shift_year >= 2019


def test_detect_consensus_shift_negative_control():
    # All supporting/neutral citations — must never claim a shift.
    contexts = [_dated_context(2015 + i, CitationStance.SUPPORT) for i in range(6)]
    contexts += [_dated_context(2021 + i, CitationStance.NEUTRAL) for i in range(4)]
    score = ConfidenceScore(
        finding_id="f2", successes=6, failures=0, lcb=0.6, label="moderate",
        citation_contexts=contexts,
    )
    result = detect_consensus_shift(score)
    assert result.shift_detected is False
    assert result.shift_year is None


def test_detect_consensus_shift_insufficient_dated_citations():
    contexts = [_dated_context(2020, CitationStance.CONTRADICT) for _ in range(2)]
    score = ConfidenceScore(
        finding_id="f3", successes=0, failures=2, lcb=0.05, label="low",
        citation_contexts=contexts,
    )
    result = detect_consensus_shift(score)
    assert result.shift_detected is False
    assert "Not enough dated citations" in result.narrative
