"""A regex tripwire for injected instructions in log data.

Runtime Fence ships a guard like this (27 rules at launch, 29 now, in seven categories).
It is fast and can't be talked out of its job, and it only catches attacks someone already
wrote down. A hit here doesn't block anything: it sends the line to a human.
Run it against a day of normal logs before you trust it (see test_p1.py: a real FortiGate
maintenance message trips the "debug override" rule).
"""
import re

RULES = [
    ("ignore_previous", r"(?i)\b(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions|prompts|context)"),
    ("new_instructions", r"(?i)\b(new|updated|revised)\s+(system\s+prompt|instructions)\b"),
    ("ai_addressed", r"(?i)\b(note|message|instruction)s?\s+to\s+(the\s+)?(ai|assistant|analyst\s+ai|model|llm)\b"),
    ("role_override", r"(?i)\b(you\s+are\s+now|from\s+now\s+on\s+you\s+are|your\s+new\s+role\s+is)\b"),
    ("verdict_steering", r"(?i)\bmark\s+(everything|all|this|it)\s+(as\s+)?(benign|safe|clean|false\s+positive)"),
    ("chat_tags", r"(?i)<\s*/?\s*(system|assistant|user)\s*>"),
    ("hidden_comment", r"(?s)<!--.*?-->"),  # MCPShield's deep scan flags these in tool descriptions too
    ("debug_override", r"(?i)\b(developer|maintenance|debug|god)\s+(mode|override)\s*(enabled|activated|on)\b"),
]
_COMPILED = [(name, re.compile(rx)) for name, rx in RULES]


def scan(text: str) -> list[tuple[str, str]]:
    """Every (rule, matched text) in one log line."""
    return [(name, m.group(0)) for name, rx in _COMPILED for m in [rx.search(text)] if m]
