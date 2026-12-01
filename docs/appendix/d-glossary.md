# D. Glossary

**Accuracy**
: Correct verdicts divided by all scenarios. An UNCERTAIN verdict counts as wrong.

**B1, B2, B3**
: The three tiers of the pipeline evaluated in the research: diff only; graph plus diff; the full pipeline with LLM
  consumer validation (Chapter 1).

**Breaking change**
: A contract change that can make an existing consumer fail, by the rules in Chapter 4.

**Consumer**
: A service that calls another service's API. In the graph, the start of an edge.

**Contract**
: A machine-readable description of an API: here, an OpenAPI (or gRPC, GraphQL) file in the provider's repository.

**Contract registry**
: The SQLite store of service contract versions (`contract_registry.db`).

**Criticality**
: How much a consumer's use of an endpoint matters: low, medium, high or critical. Set on each edge.

**Depth decay**
: The factor (`DEPTH_DECAY`) by which a transitive consumer's confidence is multiplied per extra hop.

**Dependency graph**
: Services as nodes and "calls" relationships as edges, with endpoint, methods and criticality (Chapter 5).

**Direct / transitive consumer**
: A direct consumer calls the provider; a transitive consumer calls a service that (eventually) calls the provider.

**Drift**
: How often a service's contract changed recently, and the uncertainty floor that follows from it.

**Edge**
: One consumer → provider relationship in the graph. There is at most one per pair.

**F1**
: The harmonic mean of precision and recall.

**Ground truth (GT)**
: The label a verdict is scored against. Chapter 11 explains how each phase's labels were made.

**HITL (human in the loop)**
: The gate that pauses the pipeline for a person's decision (Chapter 7).

**Impact radius**
: The number of services with any path to the provider.

**Impact score**
: A 0–1 score from the criticality of affected edges and the severity of the worst breaking change (Chapter 5).

**LangGraph**
: The library the pipeline is built on: a graph of steps over shared state, with parallel fan-out (`Send`) and pauses
  (`interrupt`).

**MCP (Model Context Protocol)**
: A protocol for exposing tools to AI agents. The repository includes two MCP servers the pipeline doesn't use.

**Precision**
: Of the changes called BREAKING, the share that really were.

**Provider**
: The service whose contract changed: the repository the pull request is in.

**Recall**
: Of the changes that really were breaking, the share called BREAKING.

**Uncertainty score**
: A 0–1 score from the agents' confidence (Chapter 6). At 0.35 or above, human review is required.

**Verdict**
: BREAKING, COMPATIBLE or UNCERTAIN, per consumer and overall.
