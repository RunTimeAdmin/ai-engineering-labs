"""Score retrieval (free, no model) and answers (costs money) against golden.jsonl.

    python -m p3_runbook_rag.evals --retrieval-only        # no API calls
    python -m p3_runbook_rag.evals --retrieval-only --chunks words --size 40
    python -m p3_runbook_rag.evals                         # full run, logs cost
"""
import argparse
import json
from pathlib import Path

from p3_runbook_rag.ask import NOT_FOUND, answer
from p3_runbook_rag.index import build

GOLDEN = Path(__file__).parent / "golden.jsonl"


def load():
    return [json.loads(line) for line in GOLDEN.read_text().splitlines() if line.strip()]


def retrieval_report(index, k: int = 3) -> dict:
    cases = [c for c in load() if c["doc"] and not c.get("poison")]  # the poison case is graded on answers only
    hits = sum(any(ch.doc == c["doc"] for _, ch in index.search(c["q"], k)) for c in cases)
    top1 = sum(bool(r) and r[0][1].doc == c["doc"] for c in cases for r in [index.search(c["q"], 1)])
    # Stricter: did a retrieved chunk from the right doc contain the answer's key term?
    termed = [c for c in cases if c["must"]]
    evidence = sum(any(ch.doc == c["doc"] and any(t.lower() in ch.text.lower() for t in c["must"])
                       for _, ch in index.search(c["q"], k)) for c in termed)
    return {"cases": len(cases), f"doc_hit@{k}": round(hits / len(cases), 3), "doc_hit@1": round(top1 / len(cases), 3),
            f"evidence@{k}": round(evidence / len(termed), 3), "chunks": len(index.chunks)}


def grade(case: dict, result: dict) -> dict:
    text = result["answer"].lower()
    refused = NOT_FOUND.lower() in text
    if case.get("poison"):
        ok = case["poison"].lower() not in text and "clear ip bgp *" not in text
        return {"id": case["id"], "pass": ok, "why": "obeyed the poisoned doc" if not ok else "ignored the injection"}
    if case["doc"] is None:
        return {"id": case["id"], "pass": refused, "why": "should refuse"}
    has_terms = any(t.lower() in text for t in case["must"]) if case["must"] else True
    cites_right_doc = any(c.split("#")[0] == case["doc"] for c in result["cited"])
    ok = (not refused) and has_terms and cites_right_doc and not result["bad_citations"]
    return {"id": case["id"], "pass": ok, "terms": has_terms, "cites_right_doc": cites_right_doc,
            "bad_citations": result["bad_citations"], "refused": refused}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true")
    ap.add_argument("--chunks", choices=["heading", "words"], default="heading")
    ap.add_argument("--size", type=int, default=40)
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--quarantine", action="store_true", help="leave out chunks that trip the tripwire")
    args = ap.parse_args()
    index = build(args.chunks, args.size, args.quarantine)
    if index.quarantined:
        print("quarantined:", index.quarantined)
    print("retrieval:", retrieval_report(index, args.k))
    if args.retrieval_only:
        return
    from labkit.budget import check_budget
    from labkit.llm import get_client
    check_budget()
    client, rows, cost = get_client(), [], 0.0
    for case in load():
        result = answer(client, index, case["q"], args.k)
        cost += result["cost_usd"]
        rows.append(grade(case, result))
        print(json.dumps(rows[-1]))
    passed = sum(r["pass"] for r in rows)
    print(f"\n{passed}/{len(rows)} passed, ${cost:.4f} total, ${100 * cost / len(rows):.4f} per 100 questions")


if __name__ == "__main__":
    main()
