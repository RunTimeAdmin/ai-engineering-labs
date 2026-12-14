"""The two tools the model may ask for. They run in your code, so they validate their own arguments."""
import difflib
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"

TOOLS = [
    {
        "name": "diff_configs",
        "description": "Unified diff of two config files from the lab's data folder. Pass file names only, such as r1_before.cfg.",
        "input_schema": {
            "type": "object",
            "properties": {"before": {"type": "string"}, "after": {"type": "string"}},
            "required": ["before", "after"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "lookup_rfc",
        "description": "Look up the standard behind a protocol or feature, from a local file. Topics: " + ", ".join(json.loads((DATA / "rfcs.json").read_text())),
        "input_schema": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


class ToolError(Exception):
    """A tool refused its input. The message goes back to the model as an is_error result."""


def _data_file(name: str) -> Path:
    # The model picks this string. Treat it like a URL parameter from the internet.
    if not isinstance(name, str) or "/" in name or "\\" in name or name.startswith("."):
        raise ToolError(f"file names only, no paths: {name!r}")
    path = DATA / name
    if path.suffix != ".cfg" or not path.is_file():
        raise ToolError(f"no such config in the lab data folder: {name!r}")
    return path


def diff_configs(before: str, after: str) -> str:
    a = _data_file(before).read_text().splitlines()
    b = _data_file(after).read_text().splitlines()
    return "\n".join(difflib.unified_diff(a, b, before, after, lineterm="", n=1)) or "(no differences)"


def lookup_rfc(topic: str) -> str:
    table = json.loads((DATA / "rfcs.json").read_text())
    entry = table.get(str(topic).lower().strip())
    if not entry:
        raise ToolError(f"unknown topic {topic!r}; known: {', '.join(table)}")
    return json.dumps(entry)


def run_tool(name: str, args: dict) -> str:
    funcs = {"diff_configs": diff_configs, "lookup_rfc": lookup_rfc}
    if name not in funcs:
        raise ToolError(f"unknown tool {name!r}")
    return funcs[name](**args)
