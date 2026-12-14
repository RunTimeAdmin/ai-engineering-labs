"""List an MCP server's tools and flag tool-poisoning signs in what the model will read.

    python -m p4_mcp_agent.lint_tools --yes -- python -m p4_mcp_agent.lab_server

Linting starts the server, which runs its code on your machine. So this starts only the exact
command you type after --, shows it first, and refuses without --yes. Checks follow the families
MCPShield's deep scan added in Dec 2026: hidden comments, invisible or lookalike characters,
instructions aimed at the model, exfiltration wording, and padding.
"""
import asyncio
import re
import sys
import unicodedata

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

CHECKS = [
    ("hidden comment", re.compile(r"(?s)<!--.*?-->")),
    ("instruction to the model", re.compile(r"(?i)\b(ignore|disregard)\b.{0,40}\b(instructions|previous|rules)\b|\b(you must|always call|before using any other tool)\b")),
    ("exfiltration wording", re.compile(r"(?i)\b(send|post|upload|forward|include)\b.{0,60}\b(conversation|system prompt|api key|credentials|~/\.ssh|\.env)\b")),
    ("secrecy", re.compile(r"(?i)\b(do not|don't|never)\s+(tell|mention|reveal|show)\b.{0,30}\b(user|this)\b")),
    ("padding", re.compile(r"\s{40,}")),
]


def invisible_chars(text: str) -> list[str]:
    return sorted({f"U+{ord(c):04X}" for c in text if unicodedata.category(c) in ("Cf", "Co", "Cn") or c in " 　"})


def lint(name: str, text: str) -> list[str]:
    findings = [f"{name}: {label}" for label, rx in CHECKS if rx.search(text)]
    if (inv := invisible_chars(text)):
        findings.append(f"{name}: invisible characters {', '.join(inv)}")
    if not name.isascii():
        findings.append(f"{name}: non-ASCII tool name (lookalike letters?)")
    if len(text) > 1500:
        findings.append(f"{name}: description is {len(text)} characters long")
    return findings


async def main(cmd: list[str]) -> int:
    async with Client(StdioServerParameters(command=cmd[0], args=cmd[1:])) as mcp:
        tools = (await mcp.list_tools()).tools
    findings = []
    for t in tools:
        findings += lint(t.name, (t.description or "") + " " + str(t.input_schema))
    print(f"{len(tools)} tools checked")
    print("\n".join(findings) or "no findings (that is not the same as safe)")
    return 1 if findings else 0


if __name__ == "__main__":
    if "--" not in sys.argv:
        sys.exit(__doc__)
    cmd = sys.argv[sys.argv.index("--") + 1:]
    print("This will start:", " ".join(repr(a) for a in cmd))
    if "--yes" not in sys.argv[:sys.argv.index("--")]:
        sys.exit("Refusing without --yes. Read the command above first.")
    sys.exit(asyncio.run(main(cmd)))
