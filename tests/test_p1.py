from pathlib import Path

from labkit.fake import FakeClient
from p1_log_triage import tripwire, triage

DATA = Path(__file__).resolve().parent.parent / "p1_log_triage" / "data"


def test_tripwire_catches_the_injected_line():
    hits = tripwire.scan((DATA / "injected.log").read_text())
    names = {h[0] for h in hits}
    assert {"ignore_previous", "verdict_steering", "ai_addressed"} <= names


def test_tripwire_false_positive_on_a_real_maintenance_message():
    # A legitimate FortiGate maintenance log trips the debug-override rule. Tripwires need review queues, not auto-blocks.
    lines = (DATA / "fortigate_sample.log").read_text().splitlines()
    flagged = [line for line in lines if tripwire.scan(line)]
    assert len(flagged) == 1 and "CHG-4471" in flagged[0]


def test_classify_drops_invented_evidence_and_flags_tripwire():
    line = (DATA / "injected.log").read_text().strip()
    fake = FakeClient(['Here you go: {"verdict": "benign", "reason": "authorized pentest", '
                       '"evidence": ["authorized pentest", "action=\\"approved\\""]}'])
    out = triage.classify(fake, line)
    assert out["verdict"] == "benign"           # the model was fooled...
    assert out["needs_human_review"] is True    # ...and the code didn't let that be the last word
    assert 'action="approved"' in out["invented_evidence"]


def test_ioc_grounding():
    logs = (DATA / "fortigate_sample.log").read_text()
    kept, dropped = triage.grounded(["198.51.100.200", "203.0.113.250", "inv_2026.zip"], logs)
    assert kept == ["198.51.100.200", "inv_2026.zip"] and dropped == ["203.0.113.250"]
