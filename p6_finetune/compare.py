"""Score any predictor on data/test.jsonl: JSON validity, risk accuracy, cost and latency.

    python -m p6_finetune.compare rules          # the code-only baseline, free
    python -m p6_finetune.compare claude         # prompted frontier model (costs money)
    python -m p6_finetune.compare http://localhost:11434/api/chat#my-ft-model   # your fine-tune via Ollama

Claim a win only when the same test set shows one.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

from labkit.jsonx import parse_model_json
from p2_config_diff.risk import floor_for_line

TEST = Path(__file__).parent / "data" / "test.jsonl"


def rules(prompt: str) -> tuple[str, float]:
    line = prompt.split(": ", 1)[1]
    risk, _ = floor_for_line(line)
    return json.dumps({"diff_line": line, "explanation": "", "risk": risk, "rfc": None}), 0.0


def claude(prompt: str) -> tuple[str, float]:
    from labkit.llm import CHEAP_MODEL, call, get_client, text_of
    system = 'Reply with one JSON object: {"diff_line", "explanation", "risk": "low"|"medium"|"high", "rfc": "RFC n" or null}.'
    response, rec = call(get_client(), "p6", model=CHEAP_MODEL, max_tokens=300, system=system,
                         messages=[{"role": "user", "content": prompt}])
    return text_of(response), rec.cost_usd


def ollama(url: str, model: str):
    def predict(prompt: str) -> tuple[str, float]:
        body = json.dumps({"model": model, "stream": False, "messages": [{"role": "user", "content": prompt}]}).encode()
        with urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": "application/json"}), timeout=120) as r:
            return json.loads(r.read())["message"]["content"], 0.0
    return predict


def score(predict) -> dict:
    rows = [json.loads(line) for line in TEST.read_text().splitlines() if line.strip()]
    valid = right = 0
    cost = 0.0
    start = time.monotonic()
    for r in rows:
        prompt, gold = r["messages"][0]["content"], json.loads(r["messages"][1]["content"])
        text, c = predict(prompt)
        cost += c
        try:
            got = parse_model_json(text)
            valid += 1
            right += got.get("risk") == gold["risk"]
        except ValueError:
            pass
    n = len(rows)
    return {"n": n, "valid_json": f"{valid}/{n}", "risk_accuracy": f"{right}/{n}",
            "cost_usd": round(cost, 4), "seconds_per_item": round((time.monotonic() - start) / n, 3)}


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "rules"
    if which == "rules":
        p = rules
    elif which == "claude":
        p = claude
    else:
        url, _, model = which.partition("#")
        p = ollama(url, model)
    print(json.dumps(score(p), indent=2))
