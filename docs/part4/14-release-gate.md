# 14. How it fits with the K11 Release Gate

The [K11 Release Gate](https://github.com/K11-Software-Solutions/k11techlab-release-gate-mcp) turns evidence files into one
release decision on every pull request: **ship**, **ship with conditions**, **needs a person** or **block**. It is described
fully in the companion manual,
[Release Readiness Agent: Shipping with Evidence](https://k11-software-solutions.github.io/k11techlab-release-readiness-book/)
(its Chapters 8 and 14).

## The short answer

**The Microservice QA System doesn't produce evidence the Release Gate reads.** The gate's `contract` evidence is
`contract-report.json`, written by the K11 API Contract QA tool's `contract-ci` command. This system's output is the `/runs`
record, GitHub issues and Slack (Chapter 10), and there's no adapter between them at this commit.

So in a pipeline that decides with the Release Gate today:

- use **API Contract QA** for the contract check that gates the merge;
- use the **Microservice QA System** where its extra ideas help: a graph across many repositories, transitive consumers,
  per-consumer LLM reasoning, uncertainty-driven escalation and drift. Treat its output as advice to the reviewer, not as
  gate evidence.

## The same idea, two implementations

Both answer *which consumers does this change break?* They make different trade-offs.

| | Microservice QA System | API Contract QA + Release Gate |
|---|---|---|
| Status | Research prototype (this book) | Released tools with versions and a CLI; the gate also has a GitHub Action |
| Who calls what | A dependency graph in SQLite, one edge per consumer–provider pair, registered by script or API | `.qa-mcp/consumers.yaml` in the provider's repository, any number of endpoints per consumer, optionally with the fields each consumer reads and sends |
| How "breaks this consumer" is decided | Path and method match, then an LLM verdict per consumer | Deterministic: path, method and, when listed, fields |
| Field-level precision | No: a consumer of an endpoint is affected by any breaking change to it | Yes, when field lists are given |
| Transitive consumers | Yes, up to 3 hops | Not described: consumers listed are direct callers |
| Formats | OpenAPI in full; operation removal only for gRPC and GraphQL | OpenAPI, Swagger, GraphQL, gRPC, AsyncAPI and SOAP through the same rules |
| Escalation to a person | Impact ≥ 0.60, 2 or more broken consumers, or high uncertainty | 2 or more consumers break, or a critical or high one does |
| Runs in CI | No (webhook server) | Yes (`contract-ci`) |
| Same input, same answer | Phases 1 and 2 yes; Phase 3 depends on the model | Yes |

## How the verdicts line up

If you read this system's results alongside the gate's contract rules:

| Microservice QA System says | Closest Release Gate rule | Gate outcome |
|---|---|---|
| A **BREAKING** consumer whose edge criticality is critical or high | `contract.breaks_critical_consumer` | 🔴 block |
| A **BREAKING** consumer with lower criticality | `contract.breaks_consumer` | 🟠 needs a person |
| Paused for human review | `contract.escalation` | 🟠 needs a person |
| **COMPATIBLE** with breaking changes, no affected consumer | `contract.breaking_unused` | 🟡 ship with conditions: confirm the consumer list is complete |
| **UNCERTAIN** consumers | (no equivalent: the gate's contract rules are deterministic) | Treat as needs a person |

Two policies differ in a way worth noticing. The gate **blocks** when a critical consumer breaks; this system lets a single
broken consumer through to the report without stopping, whatever its criticality, and only stops for two or more. If you use
both, the gate's rule is the stricter one, and it's the one that decides.

## Working with the K11 single-repository pipeline

`PAPER1_PIPELINE_URL` forwards each pull-request event to the K11 single-repository QA pipeline (the system from the first
paper in the series). The design in the paper is that a pull request merges only if both pipelines approve. At this commit,
the forwarding is all that is implemented: the two verdicts aren't combined anywhere, and there is no merge check.

## A path to using them together

Combining them for real would need, at minimum:

1. the `/hitl/approve` resume fix (Chapter 7), so reviewed runs complete;
2. a small step that turns a finished run's summary into a contract report the gate can read, or a new evidence kind in the
   gate for cross-repository impact;
3. a way to run it in CI rather than only behind a webhook.

None of these exist yet. They are natural next steps if the system moves from research prototype to tool.
