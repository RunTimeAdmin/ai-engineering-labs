"""Run the agent on all four planted faults and score it. The checkpoint is 3 of 4.

    python -m p4_mcp_agent.grade
"""
import asyncio
import json

from labkit.budget import check_budget
from p4_mcp_agent.agent import investigate

CASES = {
    "f1": ("Branch 12 users say the internet drops for a minute at a time, several times an hour.", ["crc", "physical", "optic", "cable", "fiber", "error"]),
    "f2": ("Branch 12 can't reach the data center app at 10.50.0.10. Internet works.", ["mtu"]),
    "f3": ("Branch 12 can't reach the data center app at 10.50.0.10. Internet works.", ["proxy", "selector", "phase 2", "quick mode"]),
    "f4": ("Since this morning branch 12 can't load the data center app at 10.50.0.10 over HTTPS.", ["acl", "access list", "access-list", "wan-in"]),
}


def passed(result: dict, words: list[str]) -> bool:
    text = (result.get("root_cause", "") + " " + " ".join(result.get("evidence", []))).lower()
    return any(w in text for w in words)


async def main():
    check_budget()
    score = 0
    for fault, (symptom, words) in CASES.items():
        result = await investigate(symptom, fault)
        ok = passed(result, words)
        score += ok
        print(f"{fault}: {'PASS' if ok else 'FAIL'}  calls={result['tool_calls']}  ${result['cost_usd']}  {result.get('root_cause', '')[:100]}")
    print(f"\n{score}/4 faults found (checkpoint: 3)")


if __name__ == "__main__":
    asyncio.run(main())
