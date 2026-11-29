import pytest

from research.qe.routing import Candidate, replay


def test_routing_charges_both_calls_and_uses_strong_risk_for_abstention():
    pairs = [(Candidate(1, .9, 1, 10), Candidate(0, .2, 3, 30)),
             (Candidate(1, .8, 1, 10), Candidate(1, .7, 3, 30))]
    report = replay(pairs, threshold=.5, stronger_prior=.3, cost_weight=.3)
    routed = report["calibrated"]
    assert routed["mean_cost"] == 4
    assert routed["mean_latency_ms"] == 40
    assert routed["coverage"] == .5
    assert routed["risk"] == 0
    assert report["cost_sensitive"]["routing_rate"] == 0


def test_missing_routing_pairs_fail():
    with pytest.raises(ValueError, match="matched"):
        replay([], threshold=.5, stronger_prior=.3)
