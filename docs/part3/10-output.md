# 10. Reading its output

A run produces up to four things: the `/runs/{run_id}` record, a Markdown report, GitHub issues, and a Slack message.

## `/runs/{run_id}`

| Field | Meaning |
|---|---|
| `status` | `running`, `completed` or `failed`. A run paused for human review also says `completed` |
| `summary` | The verdict and counts (below) |
| `final_report` | The Markdown report, or `null` if Phase 4 didn't run (paused, rejected, or no contract change) |
| `uncertainty_score`, `uncertainty_verdict` | From Chapter 6: the score and LOW / MEDIUM / HIGH |
| `effective_n_agents` | Only set once correlation-aware aggregation is active |
| `verdicts_downgraded` | COMPATIBLE verdicts turned into UNCERTAIN because confidence was low |
| `drift_report` | Service, window, number of versions, level, floor |
| `error` | The exception message if the run failed |

### Which run is it?

| What you see | What happened | What to do |
|---|---|---|
| `summary: null`, `final_report: null` | No contract file changed (or none was recognised: check the file name, Chapter 4) | Nothing |
| `hitl_required: true`, `final_report: null` | Paused for human review. `overall_verdict` says BREAKING whatever the reason | Read `hitl_reason` and `breaking_consumers` |
| `final_report` present | Finished | Read `overall_verdict` |
| `status: failed` | An exception: see `error` and the server log | Chapter 13 |

### The summary of a finished run

`overall_verdict` comes from the consumer verdicts:

| If… | `overall_verdict` |
|---|---|
| any consumer is BREAKING | `BREAKING` |
| otherwise, any consumer is UNCERTAIN | `UNCERTAIN` |
| otherwise (including no consumers at all) | `COMPATIBLE` |

So a COMPATIBLE verdict with `breaking_changes: 1` is not a contradiction. It means the contract change *is* structurally
breaking, but **no registered consumer** is affected. That's the A-13 case below, and it's exactly the false alarm the graph
exists to remove. It also means the verdict is only as trustworthy as the graph: an unregistered consumer looks the same as
no consumer.

## The Markdown report

From the real run of A-13 (`k11-notification-svc` pull request #9, which removes an endpoint no registered service calls):

```markdown
# Cross-Repo Impact Report

**Run ID:** `850a3997-2b8b-4b1f-834b-9ff3427eaddf`
**Provider:** `k11-notification-svc`
**PR:** #9
**Generated:** 2026-11-30 20:39 UTC

## Summary

| Metric | Value |
|--------|-------|
| Overall Verdict | **COMPATIBLE** |
| Impact Score | `0.300` |
| Impact Radius | 0 services |
| Breaking Consumers | 0 |
| Compatible Consumers | 0 |
| Uncertain Consumers | 0 |
| Verdicts Downgraded | 0 |
| Agent Uncertainty | LOW |
| Breaking Contract Changes | 1 |
| Total Violations | 0 |

## Breaking Contract Changes

- **[CRITICAL]** `GET /api/v1/notifications/{id}` — Endpoint GET /api/v1/notifications/{id} was removed
```

And from A-01, resumed after an approval with LangGraph's `Command(resume=…)` (because the `/hitl/approve` endpoint
doesn't resume; see Chapter 7), still with no model reachable:

```markdown
## Summary

| Metric | Value |
|--------|-------|
| Overall Verdict | **UNCERTAIN** |
| Impact Score | `0.422` |
| Impact Radius | 3 services |
| Breaking Consumers | 0 |
| Compatible Consumers | 0 |
| Uncertain Consumers | 2 |
| Verdicts Downgraded | 0 |
| Agent Uncertainty | HIGH |
| Breaking Contract Changes | 1 |
| Total Violations | 0 |

## Breaking Contract Changes

- **[CRITICAL]** `GET /api/v2/users/{id}` — Endpoint GET /api/v2/users/{id} was removed

## Uncertain — Manual Review Recommended

- ⚠️ `k11-payment-service` —
- ⚠️ `k11-order-service` —
```

Notice that the paused run said `BREAKING`, and the same run's final report says `UNCERTAIN`. The final report is the one to
believe. The empty text after each uncertain consumer is the model's reasoning, which is empty because the model couldn't
be reached. With a model, the report also has sections for breaking consumers, with their violations, and compatible ones.

The report is held in the run record. It isn't written to a file or posted to the pull request.

## GitHub issues

For each BREAKING consumer, Phase 4 opens the same issue in the provider's repository and in the consumer's repository
(the `repo` of its graph node), titled

```text
[Cross-Repo Impact] PR #<n> in <provider repo> breaks <consumer>
```

with the labels `cross-repo-impact`, `breaking-change` and `automated`, listing the violations. This needs `GITHUB_TOKEN`
with permission to create issues; without it the log says `GITHUB_TOKEN not set — cannot file issue in <repo>` and
carries on. None of this book's runs filed issues.

## Slack

If `SLACK_WEBHOOK_URL` is set and there is at least one BREAKING consumer (or the impact score is at least 0.4 and there are
consumers), Phase 4 posts one summary message. It's sent through a single incoming webhook, so it goes to that webhook's
channel; the per-team channels on the graph's nodes are collected but only the first channel name is passed in the payload.
Without the variable, the log says `SLACK_WEBHOOK_URL not set — Slack notification skipped`.

## The log

The server logs through Python's `logging`. With uvicorn's defaults you see warnings and errors, which include the most
useful lines: failed consumer checks, the human-review reason and skipped notifications. For the per-phase `INFO` lines
(contract diff counts, graph traversal, each consumer's verdict and confidence), configure logging at `INFO` before
starting the app.
