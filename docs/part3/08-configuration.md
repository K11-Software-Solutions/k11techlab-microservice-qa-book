# 8. Configuration

The system is configured with environment variables, loaded from `.env` in the repository root by the webhook server and
the scripts, and with the lists in `scripts/register_real_services.py`. The tables below are taken from the code at commit
`7822c5c`, not from `.env.example`. The two disagree in places, and the code wins.

## LLM

| Variable | Default in code | Notes |
|---|---|---|
| `LLM_PROVIDER` | `openai` | `anthropic` or `openai`. `.env.example` and the README suggest Anthropic is the default; it isn't |
| `LLM_MODEL` | `claude-sonnet-4-6` with anthropic, `gpt-4o` with openai | The research recommends `claude-haiku-4-5` |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` | — | Read by the LangChain client for the chosen provider |

## GitHub

| Variable | Default | Notes |
|---|---|---|
| `GITHUB_TOKEN` | empty | Used to read pull requests and files, and to **file issues** on BREAKING verdicts. Without it, public repositories are read anonymously (60 requests an hour) and no issues are filed |
| `GITHUB_WEBHOOK_SECRET` | empty | When empty, **webhook signatures are not checked**: any caller can trigger runs. Always set it outside your own machine |
| `GITHUB_ORG` | `K11-Software-Solutions` | Read only by `register_real_services.py` |

## Stores

| Variable | Default | Notes |
|---|---|---|
| `GRAPH_STORE_DB` | `dependency_graph.db` | The dependency graph |
| `CONTRACT_REGISTRY_DB` | `contract_registry.db` | Contract versions, the base fallback and drift history |
| `CALIBRATION_ENABLED` | `true` | `false` turns off the calibration log and the adaptive features |
| `CALIBRATION_DB` | `calibration.db` | |

Relative paths are relative to the directory you start the server in.

## Graph traversal and confidence

| Variable | Default | Notes |
|---|---|---|
| `TRANSITIVE_VALIDATION_ENABLED` | `true` | Include consumers two or more hops away |
| `MAX_TRANSITIVE_DEPTH` | 3 | |
| `DEPTH_DECAY` | **1.0** (no decay) | Not in `.env.example`. The transitive evaluation used 0.70 |
| `UNCERTAINTY_THRESHOLD` | 0.35 | Human review when uncertainty reaches this |
| `CONFIDENCE_DOWNGRADE_THRESHOLD` | 0.50 | COMPATIBLE below this becomes UNCERTAIN when uncertainty is HIGH |
| `CONFIDENCE_WEIGHTS` | `0.5,0.25,0.25` | Read, but the uncertainty formula in `pipeline/confidence.py` doesn't use it at this commit |

## Drift

| Variable | Default | Notes |
|---|---|---|
| `DRIFT_WINDOW_DAYS` | 30 | |
| `DRIFT_MEDIUM_THRESHOLD` | 5 | Distinct contract versions in the window |
| `DRIFT_HIGH_THRESHOLD` | 10 | |
| `DRIFT_CRITICAL_THRESHOLD` | 15 | |

The floors (0.10, 0.25, 0.40) are fixed in `analyzer/drift_detector.py`.

## Calibration research

| Variable | Default | Notes |
|---|---|---|
| `CORR_MIN_RUNS` | 10 | Runs with ground truth before correlation-aware aggregation starts |
| `CORR_REGULARIZATION` | 0.10 | |
| `CONFORMAL_ALPHA` | 0.10 | Target rate of wrong verdicts escaping review |
| `CONFORMAL_MIN_WRONG` | 10 | Wrong-verdict runs needed before the conformal threshold replaces 0.35 |
| `GT_WINDOW_HOURS` | 48 | How long after a merge to look for consumer CI failures as ground truth |

## Notifications and the companion pipeline

| Variable | Default | Notes |
|---|---|---|
| `SLACK_WEBHOOK_URL` | empty | Phase 4 posts a summary here when consumers break, or when impact ≥ 0.4 and consumers exist |
| `PAPER1_PIPELINE_URL` | empty | If set, each pull-request event is also forwarded to `<url>/webhook/github` (the K11 single-repository QA pipeline) |

## Fixed in code, not configurable

| Setting | Value | Where |
|---|---|---|
| Impact-score human-review threshold | 0.60 | `analyzer/impact_scorer.py`, `IMPACT_HITL_THRESHOLD` |
| Breaking-consumer count for human review | 2 | `analyzer/impact_scorer.py`, `BREAKING_CONSUMER_HITL_COUNT` |
| Criticality and severity weights | 1.0 / 0.75 / 0.5 / 0.25 | `analyzer/impact_scorer.py`, `graph/dependency_graph.py` |
| Contract file names | see Chapter 4 | `analyzer/contract_extractor.py` |

## In `.env.example` but not read by the code

`IMPACT_HITL_THRESHOLD`, `BREAKING_CONSUMER_HITL_COUNT`, `MONITORED_REPOS`, `CHECKPOINT_DB`, `CONTRACT_REGISTRY_MCP_URL`,
`GRAPH_STORE_MCP_URL`, `GITHUB_MCP_URL`, `SLACK_MCP_URL`, `WEBHOOK_PORT`. Setting them changes nothing. (Choose the port on
the `uvicorn` command line. Every repository that sends the webhook is analysed; there is no allow-list.)

## The graph and services

Services and edges are not environment variables. Edit `SERVICES`, `EDGES` and `CONTRACT_PATHS` in
`scripts/register_real_services.py` and run it, or call `POST /services/register` and `POST /graph/consumption` on the
running server (Appendix B). Remember that a service's node name must equal its repository name without the owner, and that
each consumer–provider pair holds one edge.
