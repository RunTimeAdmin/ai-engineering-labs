import pytest

from labkit import budget, llm
from labkit.jsonx import parse_model_json


def test_plain_and_wrapped_json():
    assert parse_model_json('{"a": 1}') == {"a": 1}
    assert parse_model_json('Sure! Here it is:\n```json\n{"a": 1}\n```\nHope that helps.') == {"a": 1}


def test_trailing_unmatched_brace_the_scamhound_case():
    # first "{" to last "}" would grab '{"risk": 80} note: see {' ... and fail
    text = 'Result: {"risk": 80, "why": "uses { in a string }"} -- note: see section {appendix'
    assert parse_model_json(text) == {"risk": 80, "why": "uses { in a string }"}


def test_no_json_raises():
    with pytest.raises(ValueError):
        parse_model_json("I can't help with that.")


def test_cost_and_unknown_model():
    assert llm.cost_usd("claude-haiku-5-5", 1_000_000, 1_000_000) == pytest.approx(0.60)
    assert llm.cost_usd("some-new-model", 1000, 1000) == 0.0


def test_budget_guard_stops_at_limit(tmp_path):
    rec = llm.CallRecord("t", "claude-opus-5-5", 100_000, 50_000, 1.0, 1.40, "end_turn")
    llm.log_call(rec)
    llm.log_call(rec)
    with pytest.raises(SystemExit):
        budget.check_budget(limit_usd=2.00)
    budget.check_budget(limit_usd=5.00)  # under the limit: no exception
