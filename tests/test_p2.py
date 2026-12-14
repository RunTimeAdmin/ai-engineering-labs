import json

import pytest

from labkit.fake import FakeClient
from p2_config_diff import explain, risk, tools


def test_tools_refuse_paths():
    for bad in ["../../etc/passwd", "/etc/shadow", ".env", "r1_before.txt"]:
        with pytest.raises(tools.ToolError):
            tools.diff_configs(bad, "r1_after.cfg")


def test_risk_floor_overrides_a_relaxed_model():
    final, why = risk.apply_floor("low", "+snmp-server community public RW")
    assert final == "high" and "read-write" in why
    assert risk.apply_floor("high", "+ip route 172.16.50.0 255.255.255.0 Null0") == ("high", "")


def test_full_loop_with_fake_model():
    report = {"changes": [{"diff_line": "+snmp-server community public RW", "explanation": "adds a community",
                           "risk": "low", "rfc": "RFC 3414"}], "summary": "One SNMP change."}
    fake = FakeClient([[("tool", "diff_configs", {"before": "r1_before.cfg", "after": "r1_after.cfg"})],
                       "```json\n" + json.dumps(report) + "\n```"])
    out = explain.explain(fake, "r1_before.cfg", "r1_after.cfg")
    assert out["status"] == "ok"
    assert out["changes"][0]["risk"] == "high" and out["changes"][0]["model_risk"] == "low"
    sent = fake.messages.calls[1]["messages"][-1]["content"][0]
    assert sent["type"] == "tool_result" and "public RW" in sent["content"] and sent["is_error"] is False


def test_tool_error_goes_back_to_the_model():
    fake = FakeClient([[("tool", "diff_configs", {"before": "../secrets.cfg", "after": "r1_after.cfg"})],
                       '{"changes": [], "summary": "Could not read the files."}'])
    explain.explain(fake, "x", "y")
    result = fake.messages.calls[1]["messages"][-1]["content"][0]
    assert result["is_error"] is True and "refused" in result["content"]


def test_bad_json_twice_is_a_clear_failure():
    fake = FakeClient(["no json here", "still not json"])
    out = explain.explain(fake, "r1_before.cfg", "r1_after.cfg")
    assert out["status"] == "UNEXPLAINED"
