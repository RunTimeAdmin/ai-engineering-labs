"""One place that talks to the model, so every lab logs tokens, latency and cost the same way.

Set LAB_FAKE=1 to run any lab offline with a scripted fake model (the tests do this).
"""
import csv
import os
import time
from dataclasses import dataclass
from pathlib import Path

# USD per million tokens (input, output). From Anthropic's model table, Nov 2026.
# Prices change: check the pricing page before you trust a cost report.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

MODEL = os.environ.get("LAB_MODEL", "claude-opus-5-5")
CHEAP_MODEL = os.environ.get("LAB_CHEAP_MODEL", "claude-haiku-5-5")
COST_LOG = Path(os.environ.get("LAB_COST_LOG", "costs.csv"))


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimated dollars for one call. Unknown model: 0.0, and the CSV says 'unpriced'."""
    price_in, price_out = PRICES.get(model, (0.0, 0.0))
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


def get_client():
    """The real Anthropic client, or the fake one when LAB_FAKE=1."""
    if os.environ.get("LAB_FAKE") == "1":
        from labkit.fake import FakeClient
        return FakeClient.default()
    import anthropic  # reads ANTHROPIC_API_KEY, or the profile from `ant auth login`
    return anthropic.Anthropic()


@dataclass
class CallRecord:
    lab: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    cost_usd: float
    stop_reason: str


def log_call(record: CallRecord, path: Path = None) -> None:
    """Append one row to the cost log. Creates the file with a header the first time."""
    path = path or COST_LOG
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "lab", "model", "input_tokens", "output_tokens", "latency_s", "cost_usd", "stop_reason", "priced"])
        w.writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), record.lab, record.model, record.input_tokens,
                    record.output_tokens, f"{record.latency_s:.2f}", f"{record.cost_usd:.6f}", record.stop_reason,
                    "yes" if record.model in PRICES else "unpriced"])


def call(client, lab: str, *, model: str = None, max_tokens: int = 2000, **kwargs):
    """messages.create plus the meter. Returns (response, CallRecord)."""
    model = model or MODEL
    start = time.monotonic()
    response = client.messages.create(model=model, max_tokens=max_tokens, **kwargs)
    latency = time.monotonic() - start
    usage = response.usage
    record = CallRecord(lab, model, usage.input_tokens, usage.output_tokens, latency,
                        cost_usd(model, usage.input_tokens, usage.output_tokens), response.stop_reason)
    log_call(record)
    return response, record


def text_of(response) -> str:
    """All the text blocks of a response, joined. Thinking and tool blocks are skipped."""
    return "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
