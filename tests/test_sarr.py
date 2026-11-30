import numpy as np
import pytest

from research.qe.sarr import em_prior, prior_correct, risk_threshold, selective, shift_distance, soft_bbse


def test_prior_identity_and_monotonicity():
    scores = np.array([0.01, 0.2, 0.9])
    assert np.allclose(prior_correct(scores, .2, .2), scores)
    assert (prior_correct(scores, .2, .6) > scores).all()
    assert np.isfinite(prior_correct([0, 1], .2, .6)).all()
    with pytest.raises(ValueError):
        prior_correct([np.nan], .2, .6)


def test_estimators_reject_uninformative_scores():
    assert soft_bbse([.2, .2], [0, 1], [.4]) is None
    assert em_prior([.2, .2], .2) is None
    assert soft_bbse([.1, .9], [0, 1], [.5]) == pytest.approx(.5)
    assert shift_distance([.2, .3], [.2, .3]) == pytest.approx(0)
    assert shift_distance([.2] * 100, [.8] * 100) > .4


def test_zero_coverage_and_multiple_thresholds():
    assert risk_threshold([.1], [0], .1, [.1, .2]) is None
    assert selective([.1], [1], None) == {"n": 1, "accepted": 0, "coverage": 0, "risk": None}
    chosen = risk_threshold([.05] * 100 + [.8] * 100, [0] * 100 + [1] * 100, .1, [.1, .9])
    assert chosen["threshold"] == .1
    assert chosen["upper_risk"] < .1


def test_fusion_partitions_are_disjoint_for_repeated_candidates():
    from types import SimpleNamespace

    from research.qe.sarr_experiment import grouped_roles

    roles = grouped_roles([SimpleNamespace(group=str(i // 2)) for i in range(32)], np.random.default_rng(17))
    assert all(len(rows) == 4 for rows in roles)
    assert len({row.group for role in roles for row in role}) == 16


def test_replay_charges_both_calls_and_rechecks_alternative():
    from research.qe.sarr_routing import replay

    quality = np.array([[10, 60], [80, 50]])
    latency = np.array([[10, 20], [10, 20]])
    tokens = np.array([[5, 10], [5, 10]])
    result = replay(quality, latency, tokens, quality < 45, np.array([[.20, .30], [.10, .20]]))
    assert result["classical_qe_routing"]["mean_generated_tokens"] == 10
    assert result["recheck_and_abstain"]["coverage"] == .5
    assert result["always_marian"]["proxy_risk"] == .5


def test_reviewer_packet_contains_no_provider_metadata():
    from research.qe.human_packet import prepare_pairs

    pairs = [{"id": "internal", "source": "Sample",
              "candidates": [{"provider": "model-a", "text": "A text"},
                             {"provider": "model-b", "text": "B text"}]}]
    packet, key = prepare_pairs(pairs, 17)
    assert set(packet[0]) == {"item", "source", "candidates"}
    for label, provider in key[0]["providers"].items():
        expected = next(row["text"] for row in pairs[0]["candidates"] if row["provider"] == provider)
        assert packet[0]["candidates"][label] == expected
    with pytest.raises(ValueError, match="unique"):
        prepare_pairs(pairs * 2, 17)
