# 7. The human-review gate

Automating the clear cases and sending the uncertain ones to a named person is the idea the whole K11 research series is
built on. In this system, the cross-repository human-in-the-loop (HITL) gate sits between Phase 3 and Phase 4.

## When it stops

`cross_repo_hitl_check` (`pipeline/hitl.py`) checks three triggers **in this order** and stops at the first that fires:

| # | Trigger | Default | Reason text it records (the first two are format examples; the third is from a real run) |
|---|---|---|---|
| 1 | Impact score ≥ `IMPACT_HITL_THRESHOLD` | 0.60 | `Impact score 0.63 >= threshold 0.6` |
| 2 | Consumers with a BREAKING verdict ≥ `BREAKING_CONSUMER_HITL_COUNT` | 2 | `3 breaking consumer(s) >= threshold 2` |
| 3 | Uncertainty score ≥ the uncertainty threshold | 0.35, or the conformal threshold once fitted | `Low agent confidence detected — uncertainty_score=0.570 >= static threshold 0.35 (verdict=HIGH)…` |

The first two thresholds are **constants in `analyzer/impact_scorer.py`**. `.env.example` lists `IMPACT_HITL_THRESHOLD` and
`BREAKING_CONSUMER_HITL_COUNT`, but the code never reads them, so changing them in `.env` has no effect. Edit the constants
instead. The uncertainty threshold *is* read from `UNCERTAINTY_THRESHOLD`.

Phase 2 also computes its own `hitl_required` with a slightly different second rule (any breaking change and an impact
radius of 2 or more). The gate overwrites it, so only the table above decides.

What the triggers mean in practice:

- **One broken consumer doesn't stop the pipeline.** In the committed Phase A run, A-05 and A-07 each broke one consumer and
  went straight to the report. The gate is aimed at wide breakage, not at every break.
- **An unsure pipeline does stop.** Trigger 3 is what catches the cases the LLM couldn't decide, and every run where the model
  can't be reached.
- If a Slack MCP client were configured, a message would go to `#cross-repo-impact`. The webhook doesn't configure one
  (Chapter 2), so in practice nothing is sent at this point.

## What a paused run looks like

When the gate fires, the pipeline stops at the `human_review_gate` node using LangGraph's `interrupt()`. Before it stops, it
stores a **preliminary summary** so that `/runs/{run_id}` has something to show. From the real A-01 run with no model:

```json
"status": "completed",
"summary": {
  "overall_verdict": "BREAKING",
  "hitl_required": true,
  "hitl_reason": "Low agent confidence detected — uncertainty_score=0.570 >= static threshold 0.35 (verdict=HIGH). Source: 2×UNCLASSIFIED. Human review required even though impact score is below threshold.",
  "impact_score": 0.4225,
  "impact_radius": 3,
  "breaking_consumers": 0,
  "uncertain_consumers": 2,
  "compatible_consumers": 0,
  "breaking_changes": 1
},
"final_report": null
```

Read it with care:

- **`overall_verdict` is always `BREAKING` on a paused run.** The preliminary summary hard-codes it, whatever fired the gate.
  Here no consumer was judged breaking (`breaking_consumers: 0`); the run paused because of uncertainty. Look at
  `hitl_required` and `hitl_reason` first.
- **`status` says `completed`.** The background task finished when the graph paused. A paused run is one with
  `hitl_required: true` and `final_report: null`.

## Approving or rejecting

The intended flow: a reviewer reads the reason, the breaking changes and the affected services, then calls

```bash
curl -X POST http://localhost:9001/hitl/approve/<run_id> \
     -H "Content-Type: application/json" \
     -d '{"decision": "approve", "reviewer": "qa-lead", "comment": "consumers will migrate"}'
```

or `/hitl/reject/<run_id>`. **Approve** means the provider may merge and consumers must adapt; the run goes on to Phase 4.
**Reject** means the provider must stay backwards compatible; the run ends at `pipeline_rejected`.

!!! danger "Resuming doesn't work at this commit"
    The endpoint answers `{"decision": "approve", "status": "resumed"}`, but the run never reaches Phase 4. The handler
    records the decision with `update_state`, then calls the pipeline again **with the original input state**. In LangGraph,
    passing input starts a new run from the beginning on the same thread, so Phases 1 to 3 run again and the gate pauses
    again. Reproduced directly against the compiled graph:

    ```text
    1st run: next = ('human_review_gate',) | interrupts = 1
    after update_state: next = ('phase4',)
    after re-invoke with original state: next = ('human_review_gate',) | final_report present: False
    ```

    Resuming the way LangGraph expects, with `Command(resume={...})`, works: the decision reaches the gate and Phase 4
    writes its report (Chapter 10 shows it). The fix in `api/webhook.py` is to resume with
    `Command(resume={"decision": decision, "reviewer": reviewer, "comment": comment})` instead of the original state. Until
    then, treat the paused run's summary and the log as the review record, and decide in your own process.

Two more things to know:

- Runs live **in memory** (`_runs` and LangGraph's `MemorySaver`). Restarting the server loses every paused run.
- When calibration is on, the reviewer's decision is meant to be recorded as a label for recalibration. Because the gate is
  never reached on resume, that doesn't happen through the API either.

## Tuning it

| You want | Change |
|---|---|
| Fewer escalations for single-team breaks | Nothing: one broken consumer already doesn't escalate |
| Every break to a critical consumer reviewed | Lower `BREAKING_CONSUMER_HITL_COUNT` to 1 in `analyzer/impact_scorer.py` |
| Fewer escalations from uncertainty | Raise `UNCERTAINTY_THRESHOLD` (but first make sure a model is reachable: without one, uncertainty is always high) |
| Volatile services always reviewed | Keep the drift floors: CRITICAL drift sets uncertainty to at least 0.40 |
