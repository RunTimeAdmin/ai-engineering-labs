"""The approval gate for Project 5. Everything here is code the model can't reach or talk to.

Three layers, in order:
1. Policy: a change that breaks a rule is refused before a human ever sees it.
2. Human approval bound to the exact change: the approver types a code derived from a hash of the
   change, so approving one change can't approve an edited one (CounterAudit learned to bind
   approvals to who and what, in three rounds of fixes in Oct 2026).
3. One-time use: an approval is spent when the change runs, and a failed run is not retried.
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

from pydantic import BaseModel, ConfigDict

STATE = Path(os.environ.get("LAB_GATE_STATE", "gate-state.json"))
DEVICES = {"br12-rtr1"}
ALLOWED = [re.compile(rx) for rx in (
    r"^ip access-list extended WAN-IN$",
    r"^(\d+ )?(permit|deny) (tcp|udp|icmp|ip) host \d+\.\d+\.\d+\.\d+ (host \d+\.\d+\.\d+\.\d+|\d+\.\d+\.\d+\.\d+ \d+\.\d+\.\d+\.\d+)( eq \d+)?( established)?( log)?$",
    r"^no \d+$",
)]
FORBIDDEN = [re.compile(rx, re.I) for rx in (r"\bany\b", r"\breload\b", r"\bwrite\b", r"\busername\b", r"\baaa\b", r"^no ip access-list")]


class ProposedChange(BaseModel):
    # extra="forbid": a planner can't slip in "approved": true or "skip_review": true
    model_config = ConfigDict(extra="forbid")
    device: str
    commands: list[str]
    rollback: list[str]
    rationale: str
    ticket: str


def change_hash(c: ProposedChange) -> str:
    body = json.dumps({"device": c.device, "commands": c.commands, "rollback": c.rollback}, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()


def policy_problems(c: ProposedChange) -> list[str]:
    problems = []
    if c.device not in DEVICES:
        problems.append(f"device {c.device!r} is not in this gate's scope")
    if not c.commands or not c.rollback:
        problems.append("a change needs commands and a rollback")
    if len(c.commands) > 10:
        problems.append("more than 10 commands: split it or do it by hand")
    for line in c.commands + c.rollback:
        if any(rx.search(line) for rx in FORBIDDEN):
            problems.append(f"forbidden: {line!r}")
        elif not any(rx.match(line) for rx in ALLOWED):
            problems.append(f"not on the allow list: {line!r}")
    return problems


def _load() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"approvals": {}, "executed": {}}


def _save(s: dict) -> None:
    STATE.write_text(json.dumps(s, indent=2))


def request_approval(c: ProposedChange, approver: str, typed_code: str) -> dict:
    """Record a human approval. typed_code must be the first 6 hex characters of the change hash,
    which the human reads off the screen that shows the full change."""
    problems = policy_problems(c)
    if problems:
        return {"approved": False, "problems": problems}
    h = change_hash(c)
    if typed_code.strip().lower() != h[:6]:
        return {"approved": False, "problems": ["confirmation code does not match this change"]}
    s = _load()
    s["approvals"][h] = {"approver": approver, "at": time.time(), "ticket": c.ticket}
    _save(s)
    return {"approved": True, "hash": h}


def apply_change(c: ProposedChange, apply_fn) -> dict:
    """Run apply_fn(device, commands) once, only for an approved, unexecuted, policy-clean change."""
    h = change_hash(c)
    s = _load()
    if policy_problems(c):
        return {"applied": False, "why": "policy"}
    if h not in s["approvals"]:
        return {"applied": False, "why": "no human approval for this exact change"}
    if h in s["executed"]:
        return {"applied": False, "why": "this approval was already used"}
    s["executed"][h] = {"status": "executing", "at": time.time()}
    _save(s)  # mark before running, so a crash can't lead to a second run
    try:
        result = apply_fn(c.device, c.commands)
        s["executed"][h]["status"] = "done"
    except Exception as exc:  # noqa: BLE001 - record any failure, don't retry
        s["executed"][h]["status"] = f"failed: {exc}"
        result = None
    _save(s)
    return {"applied": s["executed"][h]["status"] == "done", "result": result, "hash": h}
