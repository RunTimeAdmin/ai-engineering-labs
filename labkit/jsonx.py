"""Get one JSON object out of whatever the model sent back.

Models wrap JSON in sentences and code fences. ScamHound's first fix (May 20, 2026) took
everything from the first "{" to the last "}". Two commits later that broke on trailing text
with an unmatched brace, so it became this: walk the text, track strings and escapes,
and return the first object whose braces balance.
"""
import json


def first_json_object(text: str) -> str:
    """The first brace-balanced {...} in text, or "" if there is none."""
    start, depth, in_string, escaped = -1, 0, False, False
    for i, ch in enumerate(text):
        if start == -1:
            if ch == "{":
                start, depth = i, 1
            continue
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return ""


def parse_model_json(text: str) -> dict:
    """Plain json.loads first; then the first balanced object. Raises ValueError if neither works."""
    text = (text or "").strip()
    try:
        value = json.loads(text)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    candidate = first_json_object(text)
    if not candidate:
        raise ValueError("no JSON object in model output")
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON object did not parse: {exc}") from exc
