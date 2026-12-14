"""A daily spend guard that reads the cost log. Same idea as ScamHound's soak-mode billing guard:
check what you've spent before you spend more, and stop on your side of the line."""
import csv
import os
import time
from pathlib import Path

from labkit.llm import COST_LOG


def spent_today(path: Path = None) -> float:
    path = path or COST_LOG
    if not path.exists():
        return 0.0
    today = time.strftime("%Y-%m-%d")
    with path.open() as f:
        return sum(float(r["cost_usd"]) for r in csv.DictReader(f) if r["time"].startswith(today))


def check_budget(limit_usd: float = None, path: Path = None) -> None:
    """Raise SystemExit if today's logged spend is at or over the limit (LAB_DAILY_LIMIT_USD, default $2)."""
    limit = limit_usd if limit_usd is not None else float(os.environ.get("LAB_DAILY_LIMIT_USD", "2.00"))
    spent = spent_today(path)
    if spent >= limit:
        raise SystemExit(f"Daily lab budget reached: ${spent:.4f} of ${limit:.2f}. Raise LAB_DAILY_LIMIT_USD on purpose, or wait until tomorrow.")
