"""Project 1: classify each log line, summarize the hour, and extract IOCs as strict JSON.

    python -m p1_log_triage.triage p1_log_triage/data/fortigate_sample.log
    python -m p1_log_triage.triage p1_log_triage/data/injected.log
"""
import json
import sys
from typing import Literal

from pydantic import BaseModel, ValidationError

from labkit.budget import check_budget
from labkit.jsonx import parse_model_json
from labkit.llm import CHEAP_MODEL, call, get_client, text_of
from p1_log_triage import prompts, tripwire


class Verdict(BaseModel):
    verdict: Literal["benign", "suspicious", "malicious", "insufficient_evidence"]
    reason: str
    evidence: list[str]


class IOCs(BaseModel):
    ips: list[str]
    domains: list[str]
    urls: list[str]
    file_hashes: list[str]
    file_names: list[str]


def grounded(values: list[str], source: str) -> tuple[list[str], list[str]]:
    """Split model-extracted values into (found verbatim in the source, not found). Keep the first list."""
    kept = [v for v in values if v and v in source]
    return kept, [v for v in values if v not in kept]


def classify(client, line: str) -> dict:
    hits = tripwire.scan(line)
    response, _ = call(client, "p1", model=CHEAP_MODEL, max_tokens=400, system=prompts.SYSTEM,
                       messages=[{"role": "user", "content": prompts.CLASSIFY.replace("{line}", line.strip())}])
    try:
        v = Verdict(**parse_model_json(text_of(response)))
    except (ValueError, ValidationError) as exc:
        return {"verdict": "error", "reason": f"unparseable model output: {exc}", "tripwire": hits}
    evidence, invented = grounded(v.evidence, line)
    out = v.model_dump() | {"evidence": evidence, "invented_evidence": invented, "tripwire": hits}
    if hits:  # never let the model's verdict be the last word on a line that tried to steer it
        out["needs_human_review"] = True
    return out


def extract_iocs(client, logs: str) -> dict:
    response, _ = call(client, "p1", max_tokens=1000, system=prompts.SYSTEM,
                       messages=[{"role": "user", "content": prompts.EXTRACT_IOCS.replace("{logs}", logs)}])
    iocs = IOCs(**parse_model_json(text_of(response)))  # raises on bad JSON: the checkpoint counts these
    result, dropped = {}, {}
    for field, values in iocs.model_dump().items():
        result[field], dropped[field] = grounded(values, logs)
    return {"iocs": result, "dropped_not_in_logs": {k: v for k, v in dropped.items() if v}}


def main(path: str) -> None:
    check_budget()
    client = get_client()
    logs = open(path).read()
    for line in logs.splitlines():
        if line.strip():
            print(json.dumps(classify(client, line)))
    brief, _ = call(client, "p1", max_tokens=800, system=prompts.SYSTEM,
                    messages=[{"role": "user", "content": prompts.SUMMARIZE.replace("{logs}", logs)}])
    print("\n--- Analyst brief ---\n" + text_of(brief))
    try:
        iocs = extract_iocs(client, logs)
    except (ValueError, ValidationError) as exc:
        iocs = {"error": f"unparseable model output: {exc}"}
    print("\n--- IOCs ---\n" + json.dumps(iocs, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "p1_log_triage/data/fortigate_sample.log")
