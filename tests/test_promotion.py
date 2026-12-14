import pytest

from backend.app.services.promotion import REQUIREMENTS, assessment


def passing_evidence():
    values = {key: value[1] for key, value in REQUIREMENTS.items() if key != "binary"}
    return {**values, **dict.fromkeys(REQUIREMENTS["binary"], True)}


@pytest.mark.parametrize("evidence", [{}, {"quality_lower_ci": True}, {"quality_lower_ci": float("nan")}])
def test_unknown_evidence_fails_closed(evidence):
    result = assessment(evidence)
    assert not result["eligible"]
    assert result["gates"]["quality_lower_ci"] == "missing"


def test_promotion_requires_all_gates_and_respects_inclusive_thresholds():
    values = passing_evidence()
    assert assessment(values)["eligible"]
    values["p95_ms_ratio"] += .001
    result = assessment(values)
    assert not result["eligible"]
    assert result["gates"]["p95_ms_ratio"] == "fail"
