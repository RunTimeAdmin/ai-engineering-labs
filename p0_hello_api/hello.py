"""Project 0: send one prompt to two models, print the answers side by side, log the meter.

    python -m p0_hello_api.hello "Why might an LLM state the wrong port for BGP?"
"""
import sys
import textwrap

from labkit.budget import check_budget
from labkit.llm import CHEAP_MODEL, MODEL, call, get_client, text_of

PROMPT = "In two sentences: what TCP port does BGP use, and how sure are you?"


def main(prompt: str) -> None:
    check_budget()
    client = get_client()
    rows = []
    for model in (MODEL, CHEAP_MODEL):
        response, rec = call(client, "p0", model=model, max_tokens=400,
                             messages=[{"role": "user", "content": prompt}])
        rows.append((model, text_of(response), rec))
    for model, answer, rec in rows:
        print(f"== {model}  in={rec.input_tokens} out={rec.output_tokens} "
              f"{rec.latency_s:.1f}s ${rec.cost_usd:.5f} stop={rec.stop_reason}")
        print(textwrap.fill(answer, 88), "\n")
    print("Logged to costs.csv. Run it three times and compare: same prompt, different answers?")


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or PROMPT)
