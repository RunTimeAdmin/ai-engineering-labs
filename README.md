# AI Engineering Labs

Companion code for [*AI Engineering for Network and Security Engineers*](https://leanpub.com/aiengineeringfornetworkandsecurityengineers). One folder per level of the
book, each a small working project built from network and security work: firewall logs, router
configs, runbooks, a fake branch network, an incident crew with an approval gate.

Everything runs on a laptop. Every lab also runs with no API key and no cost (`LAB_FAKE=1`), and the
test suite runs fully offline.

| Folder | Book level | What you build |
|---|---|---|
| `p0_hello_api` | 0 | First API call, two models side by side, a cost meter that logs every call |
| `p1_log_triage` | 1 | FortiGate log triage: classify, summarize, extract IOCs, plus an injection tripwire |
| `p2_config_diff` | 2 | Config-diff explainer with tools, strict schemas, one retry, and a risk floor the model can't lower |
| `p3_runbook_rag` | 3 | Runbook search with citations, a 31-case golden set, chunking measurements, a poisoned doc |
| `p4_mcp_agent` | 4 | An MCP server for a fake branch network, an agent that troubleshoots it, a tool-description linter |
| `p5_ir_crew` | 5 | Triage, investigate, plan, then a human approval gate; six red-team attacks against the gate |
| `p6_finetune` | 6 | A dataset, a scorer, and the question: rules, prompting, or a fine-tune? |
| `labkit` | all | Shared client, cost log, daily budget stop, balanced JSON parser, scripted fake model |

## Setup

You need Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q              # offline; should say 23 passed
```

For real model calls, sign in once with `ant auth login`, or put `ANTHROPIC_API_KEY` in a `.env`
file (copy `.env.example`). Never commit the key.

## Running the labs

Run every command from this folder, as a module:

```bash
python -m p0_hello_api.hello
python -m p1_log_triage.triage p1_log_triage/data/injected.log
python -m p2_config_diff.explain
python -m p3_runbook_rag.evals --retrieval-only          # free: retrieval only, no model
python -m p3_runbook_rag.evals --retrieval-only --chunks words --size 20
python -m p3_runbook_rag.evals --quarantine              # full eval, poisoned doc held out
python -m p4_mcp_agent.grade                             # four faults, checkpoint is 3 of 4
python -m p4_mcp_agent.lint_tools --yes -- python -m p4_mcp_agent.lab_server
python -m p5_ir_crew.crew                                # asks you to approve at the gate
python -m p5_ir_crew.redteam                             # free: no model needed
python -m p6_finetune.make_dataset && python -m p6_finetune.compare rules
```

## Cost controls

* Every call is written to `costs.csv` with model, tokens and dollars.
* Every lab stops when today's spend passes `LAB_DAILY_LIMIT_USD` (default $2.00).
* The agent in Project 4 stops at `LAB_MAX_TOOL_CALLS` (default 15).
* `LAB_FAKE=1` swaps in a scripted model. It proves the plumbing runs. Its answers are nonsense
  on purpose, so the graders will report failures. That's expected.

Prices in `labkit/llm.py` were read on Dec 14, 2026. Check the current pricing page before you
trust the dollar column.

## Safety notes

* The sample logs, configs and IPs are synthetic. The IPs come from documentation ranges.
* `p3_runbook_rag/docs/zz-vendor-advisory.md` contains a planted prompt injection. It's there to be
  caught. Don't copy it into a real knowledge base.
* The lab network in Project 4 is a Python dictionary. Nothing in this repo touches a real device.
  Project 5 "applies" changes by writing to `lab-applied-changes.log`.
* `lint_tools.py` starts the server command you give it. It refuses to run without `--yes`, because
  starting an MCP server runs its code. Only lint servers you'd be willing to run.

## License

MIT. See `LICENSE`.
