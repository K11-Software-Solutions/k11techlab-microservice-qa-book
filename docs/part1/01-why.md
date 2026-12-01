# 1. Breaks that live between repositories

> "All checks have passed."

In a microservice system that sentence is true more often than it is useful. A pull request in the user service is checked
in the user service's repository: its unit tests, its integration tests, its linters. If the change removes
`GET /api/v2/users/{id}`, the user service's own tests were updated in the same pull request, so they pass.

The services that *call* that endpoint live in other repositories. Their tests run against their own mocks of the user
service, which still have the old endpoint. They pass too. The break appears when the services meet: in a shared test
environment, in staging, or in production.

```text
k11-user-service  (pull request removes GET /api/v2/users/{id})
        ▲               ▲                  ▲
        │ calls         │ calls            │ calls
k11-order-service  k11-payment-service  k11-notification-svc
   (breaks)           (breaks)            (calls /{id}/contact, unaffected)
```

## Why the usual tools miss it

| Tool | What it sees | What it misses |
|---|---|---|
| The provider's own CI | The provider's code and tests | Every caller in another repository |
| A spec-diff tool | That the change is "breaking" | *Who* it breaks: every removal looks equally serious, so warnings get ignored |
| Consumer-driven contract tests (e.g. Pact) | Consumers that wrote and published contracts | Consumers that never did; transitive consumers |
| A shared staging environment | Everything, eventually | It finds out after merge, often days later |

The missing piece is a **map of who calls what**, consulted at the moment a contract changes.

## The idea in one paragraph

Keep a **dependency graph** of your services: an edge from *order-service* to *user-service* means "order-service calls
`GET /api/v2/users/{id}` on user-service, and it matters this much". When a pull request changes user-service's API
contract, **diff** the old and new contracts to find the breaking changes, **walk the graph** to find the services that
call the changed endpoints, and **check each of those consumers**, in parallel, against the change. If the change breaks
several consumers, or the checks are unsure, **stop and ask a person** before merging.

That is what the K11tech Microservice QA System does, in four phases:

1. **Contract extraction.** Find the contract files in the pull request (OpenAPI, protobuf, GraphQL, AsyncAPI), parse the
   base and head versions, and classify every change as breaking or not.
2. **Dependency graph traversal.** Find the consumers of the changed endpoints, direct and transitive, and score the impact.
3. **Consumer validation.** One LLM agent per affected consumer decides *BREAKING*, *COMPATIBLE* or *UNCERTAIN* for that
   consumer.
4. **Impact report.** Write a report, file an issue in the provider's and each broken consumer's repository, and notify
   teams.

Between Phases 3 and 4 sits a **human-review gate** that pauses the pipeline when the impact is high, two or more consumers
break, or the agents' confidence is low.

## Three tiers, one question each

The research evaluated the pipeline at three depths. They answer different questions, and keeping them apart is the key to
reading the results correctly.

| Tier | What runs | The question it answers | Needs |
|---|---|---|---|
| **B1** Diff only | Phase 1 | Is this contract change structurally breaking? | Nothing but the two contract versions |
| **B2** Graph + diff | Phases 1–2 | Does a breaking change touch an endpoint a registered consumer calls? | A dependency graph |
| **B3** Full pipeline | Phases 1–4 | Will this change break *this* consumer, given how it uses the API? | A graph and an LLM API key |

B1 is deterministic and needs no setup, which is why it could be evaluated on 59 open-source pull requests. B2 and B3 only
mean something for services whose consumers are registered in the graph. Chapter 11 shows the numbers for each tier.

## What it is, and what it isn't

**It is** a working, tested research prototype of cross-repository impact analysis: 266 tests pass, the webhook server
runs, and the pipeline runs end to end on real pull requests.

**It isn't** a packaged product. There are no releases, no GitHub Action, and no installer. It is configured by editing a
Python script and environment variables, and some documented pieces don't work as written (the Docker setup, the MCP
servers, resuming after human review; see Chapter 12). If you want deterministic, consumer-aware contract checking in CI
today, the K11 API Contract QA tool and the K11 Release Gate do that job; Chapter 14 explains how the two fit together.

The value of this system is the **approach**: the graph, the per-consumer reasoning, the uncertainty-driven escalation,
and an evaluation you can re-run.
