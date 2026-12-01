# 2. The system at a glance

## The pipeline

The pipeline is a LangGraph `StateGraph` (`pipeline/orchestrator.py`). Each phase is its own compiled subgraph, and every
node reads from and writes to one shared state dictionary (`pipeline/state.py`).

```mermaid
flowchart TD
    W["GitHub pull_request webhook · POST /webhook/github"] --> P1
    P1["Phase 1: contract extraction · extract_contract, then detect_drift"] -->|"no contract change"| E1["Stop"]
    P1 -->|"changed endpoints"| P2["Phase 2: dependency graph · traverse_graph"]
    P2 --> P3["Phase 3: consumer validation · one agent per consumer, in parallel"]
    P3 --> AC["aggregate_confidence"]
    AC --> CU["classify_uncertainty"]
    CU --> H{"hitl_check"}
    H -->|"not required"| P4["Phase 4: impact report"]
    H -->|"required"| G["human_review_gate · pauses for a decision"]
    G -->|"approve"| P4
    G -->|"reject"| R["pipeline_rejected"]
    P4 --> E2["Done"]
    R --> E2
```

Two details in the code differ from the README's diagram, and both matter when you read results:

- **The human-review check runs after Phase 3, not before.** The consumer verdicts are needed to count breaking consumers,
  so the gate sees them.
- **The only early exit is after Phase 1, when no contract endpoints changed.** A breaking change with no registered
  consumers still runs Phases 2 to 4 (quickly, with no LLM calls) and ends with a report.

## The agents

| Agent | Phase | Uses an LLM? | Job |
|---|---|---|---|
| `ContractExtractorAgent` | 1 | No | Finds contract files in the pull request, fetches base and head versions from GitHub, diffs them |
| `DependencyGraphAgent` | 2 | No | Loads the graph, finds affected consumers, computes the impact score and radius |
| `ContractComplianceAgent` | 3 | **Yes** | One instance per consumer: decides BREAKING, COMPATIBLE or UNCERTAIN for that consumer |
| Uncertainty classifier | after 3 | **Yes** | For low-confidence verdicts, labels the cause as missing data or unclear scope |
| `ImpactReportAgent` | 4 | No | Summarises, renders the Markdown report, files GitHub issues, posts to Slack |

Everything except the compliance agent and the uncertainty classifier is deterministic. With no LLM reachable, the
pipeline still runs, and each consumer comes back UNCERTAIN (Chapter 6 shows exactly what happens).

## The two stores

| Store | File (default) | Holds |
|---|---|---|
| Dependency graph | `dependency_graph.db` | Services (nodes) and consumption edges, saved as a NetworkX node-link snapshot in SQLite |
| Contract registry | `contract_registry.db` | Registered services and versioned contract snapshots, used as a fallback base and for drift detection |

A third, optional store, `calibration.db`, records per-consumer confidence and verdicts for the calibration research
features (Chapter 6). Set `CALIBRATION_ENABLED=false` to turn it off.

The repository includes two **MCP servers** (`mcps/contract_registry_mcp`, `mcps/graph_store_mcp`) that wrap these stores.
In the code as it stands, the pipeline doesn't use them: the webhook never registers MCP clients, so every agent falls back
to reading the SQLite files directly. You will see this in the logs on every run:

```text
MCP graph load failed (MCP server 'graph_store' not registered) — trying SQLite
Failed to store contract in registry: MCP server 'contract_registry' not registered
```

That is harmless. It does mean you can ignore the MCP servers to run the system (and with today's `fastmcp` they don't
start; see Chapter 12).

## What runs where

| You run | It is | Port |
|---|---|---|
| `uvicorn api.webhook:app` | The FastAPI webhook server: receives pull-request events, runs the pipeline in the background, serves results | 9001 in the docs |
| `scripts/register_real_services.py` | One-off setup: writes services and edges to the graph, and baseline contracts to the registry | — |
| `scripts/run_*_eval.py` | The research evaluations | — |

There is no CLI that runs the pipeline on one pull request and exits, and no GitHub Action. Chapter 9 covers the ways to
run it, including a small script that drives the real webhook in-process.

## The repository layout

```text
agents/       the five agents
analyzer/     contract parsing, the breaking-change rules, impact scoring, drift detection
contracts/    contract models, the registry, the diff entry point
graph/        the dependency graph, consumer matching, graph persistence
pipeline/     the LangGraph phases, confidence aggregation, the human-review gate
api/          the FastAPI webhook server
calibration/  calibration study features (recording, recalibration, conformal threshold)
mcps/         two MCP servers wrapping the stores (not used by the pipeline)
scripts/      registration and the research evaluations
eval/         scenarios and committed evaluation results
tests/        266 unit and integration tests
docs/         design notes and evaluation reports
```
