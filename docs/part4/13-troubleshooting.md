# 13. Troubleshooting

## Setting up

| Symptom | Cause and fix |
|---|---|
| `UnicodeEncodeError` printing `→` or `✅` on Windows | The console isn't UTF-8. Set `PYTHONIOENCODING=utf-8` |
| `pip install` fails with "file in use" / access denied on Windows | The folder is synced by OneDrive or similar. Clone somewhere else, such as `C:\work` |
| `ModuleNotFoundError: No module named 'fastmcp'` | You're starting an MCP server. They aren't needed (Chapter 2), and they don't start with current `fastmcp` anyway |
| `docker compose up` fails: `Dockerfile.mcp` not found | The Dockerfile isn't in the repository. Use `uvicorn` |
| pytest prints `PytestDeprecationWarning … asyncio_default_fixture_loop_scope` | Harmless |
| Registration prints `! GITHUB_TOKEN not set — cannot fetch from GitHub` | The script needs a token to fetch baseline contracts. The graph part still worked |

## Sending pull requests

| Symptom | Cause and fix |
|---|---|
| `{"status": "ignored", "event": ""}` | No `X-GitHub-Event: pull_request` header (the README's snippet leaves it out) |
| `{"status": "ignored", "action": "closed"}` | Only `opened`, `synchronize` and `reopened` start a run |
| `401 Invalid signature` | The body was signed with a different secret, or re-serialised after signing. Sign the exact bytes you send |
| `500` from the webhook | Usually a payload missing `pull_request.base.ref` or `head.sha` |
| Webhook accepted with no signature | `GITHUB_WEBHOOK_SECRET` is empty, so signatures aren't checked. Set it |
| `/runs/<id>` gives `404 Run … not found` | Wrong ID, or the server restarted: runs are kept in memory |

## Results you didn't expect

| Symptom | Cause and fix |
|---|---|
| `summary: null` and no report although the spec changed | The file isn't named `openapi.yaml`, `swagger.json`, … (Chapter 4), or GitHub couldn't be read (anonymous rate limit: set `GITHUB_TOKEN`) |
| COMPATIBLE with `breaking_changes` > 0 | No registered consumer calls the changed endpoint with that method. Right if the graph is complete; check the graph if not |
| A consumer you expected wasn't checked | Its edge pattern or method doesn't match the changed endpoint, or it was overwritten by a second edge to the same provider (Chapter 5). Load the graph and look |
| Every consumer UNCERTAIN, empty reasoning; log shows `Compliance check for … failed: Connection error.` | The model can't be reached: no API key, no network, or a proxy. With the key in `.env`, check `LLM_PROVIDER` too: the default is `openai` |
| `Compliance check … failed` with a JSON error | The model's reply wasn't valid JSON. The consumer becomes UNCERTAIN. Try another model |
| Paused run says `overall_verdict: BREAKING` with `breaking_consumers: 0` | It paused for uncertainty; the paused summary always says BREAKING (Chapter 7) |
| Human review never triggers on impact score | The 0.60 threshold needs very wide, critical impact (Chapter 5). Breaking-consumer count and uncertainty trigger first |
| Changed `IMPACT_HITL_THRESHOLD` in `.env`, nothing changed | It isn't read. Edit `analyzer/impact_scorer.py` |
| Transitive consumers carry no decay | `DEPTH_DECAY` defaults to 1.0. Set `0.70` |
| Drift level always LOW | New contract versions aren't being stored (Chapter 12) |

## Human review

| Symptom | Cause and fix |
|---|---|
| `/hitl/approve` says `resumed` but no report appears | The resume path restarts the run (Chapter 7). Known issue at this commit |
| Paused runs gone | The server restarted. Runs and checkpoints are in memory |

## Logs to expect on every run

These two lines are normal and harmless:

```text
MCP graph load failed (MCP server 'graph_store' not registered) — trying SQLite
Failed to store contract in registry: MCP server 'contract_registry' not registered
```

These tell you something wasn't configured, and the run carried on:

```text
GITHUB_TOKEN not set — cannot file issue in <repo>
SLACK_WEBHOOK_URL not set — Slack notification skipped
```

## Getting help

Open an issue on the [system's repository](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system/issues)
with the commit you're on (`git rev-parse --short HEAD`), the versions of `langgraph` and `langchain-core`, the request you
sent and the `/runs` output. Remove tokens and secrets first.
