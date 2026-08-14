"""Unit tests for the Beta-Binomial LCB math (ported from Trace-API's
scorer.py) and the confidence-label thresholds. No API calls — pure math."""
import scipy.stats

from agents.confidence import _label, compute_lcb


def test_compute_lcb_matches_beta_ppf_directly():
    # compute_lcb should be exactly the 5th percentile of Beta(1+successes, 3+failures)
    for successes, failures in [(0, 0), (5, 0), (0, 5), (10, 2), (2, 10)]:
        expected = scipy.stats.beta.ppf(0.05, 1 + successes, 3 + failures)
        assert compute_lcb(successes, failures) == expected


def test_compute_lcb_no_evidence_is_low():
    # Beta(1,3) prior with zero evidence should sit low — no free pass to "high"
    lcb = compute_lcb(0, 0)
    assert 0.0 <= lcb < 0.2


def test_compute_lcb_increases_with_more_support():
    lcb_weak = compute_lcb(2, 0)
    lcb_strong = compute_lcb(20, 0)
    assert lcb_strong > lcb_weak


def test_compute_lcb_decreases_with_contradiction():
    lcb_clean = compute_lcb(5, 0)
    lcb_contradicted = compute_lcb(5, 5)
    assert lcb_contradicted < lcb_clean


def test_compute_lcb_bounded_zero_to_one():
    for successes, failures in [(0, 0), (100, 0), (0, 100), (50, 50)]:
        lcb = compute_lcb(successes, failures)
        assert 0.0 <= lcb <= 1.0


def test_label_zero_evidence_is_insufficient_regardless_of_lcb():
    # Guards the case that actually broke a real run: an LCB can be
    # numerically nonzero (Beta(1,3) prior) even with zero citation contexts.
    assert _label(lcb=0.5, evidence_count=0) == "insufficient-evidence"


def test_label_thresholds():
    assert _label(lcb=0.71, evidence_count=3) == "high"
    assert _label(lcb=0.70, evidence_count=3) == "moderate"  # boundary is exclusive
    assert _label(lcb=0.41, evidence_count=3) == "moderate"
    assert _label(lcb=0.40, evidence_count=3) == "low"  # boundary is exclusive
    assert _label(lcb=0.0, evidence_count=3) == "low"
