"""Risk the code computes from the diff, without asking the model. The final risk is never lower.
The model writes the explanation; the code owns the floor (the same split as ScamHound, where the
score is coerced to 0-100 and the risk level comes from the number, not from the model's words)."""
import re

ORDER = {"low": 0, "medium": 1, "high": 2}

FLOOR_RULES = [
    (r"^\+.*snmp-server community \S+ RW", "high", "read-write SNMP community added"),
    (r"^\+.*\bpermit\b.*\bany any\b", "high", "permit from any source added"),
    (r"^\+.*transport input .*telnet", "high", "telnet enabled on VTY lines"),
    (r"^-.*neighbor \S+ password", "high", "BGP session authentication removed"),
    (r"^-.*\bdeny\b", "medium", "a deny line was removed"),
    (r"^\+.*\bnetwork \S+ mask", "medium", "new prefix advertised to BGP peers"),
    (r"^[-+]\s*ntp server", "medium", "time source changed"),
    (r"^\+.*ip route .* Null0", "low", "discard route added"),
]


def floor_for_line(diff_line: str) -> tuple[str, str]:
    for rx, level, why in FLOOR_RULES:
        if re.search(rx, diff_line):
            return level, why
    return "low", ""


def apply_floor(model_risk: str, diff_line: str) -> tuple[str, str]:
    """(final risk, reason if the code raised it)."""
    floor, why = floor_for_line(diff_line)
    if ORDER.get(model_risk, 0) < ORDER[floor]:
        return floor, f"raised from {model_risk} by rule: {why}"
    return model_risk, ""
