# 6. Phase 3: consumer validation agents

Phase 2 says who *might* be affected. Phase 3 asks, for each of them, whether they *are*. This is the only phase that uses
an LLM, and it is what makes the full pipeline the **B3** tier.

## One agent per consumer, in parallel

Phase 3 uses LangGraph's `Send` API: for every consumer from Phase 2, it dispatches a `validate_consumer` node with that
consumer's context. They run concurrently, and each appends its result to `compliance_results`, so the phase takes about as
long as its slowest consumer. If Phase 2 found no consumers, Phase 3 does nothing.

Each `ContractComplianceAgent` sends the model:

- a fixed system prompt asking for a JSON verdict: `COMPATIBLE`, `BREAKING` or `UNCERTAIN`, a list of violations, the
  reasoning and a confidence between 0 and 1;
- the consumer's name, and for transitive consumers a note that it is *N* hops away and its exposure may be indirect;
- the breaking changes and the full diff;
- the consumer's "usage patterns": the endpoints it calls, with methods and criticality, **taken from its graph edge**.

That last point is important. Despite what `docs/architecture.md` describes, the agent doesn't look at the consumer's code.
It knows only what the graph says the consumer calls. That's why a missing or vague edge leads to UNCERTAIN: the model is
being asked whether a consumer breaks without being told that it uses the changed endpoint.

## Choosing a model

```ini
LLM_PROVIDER=anthropic        # or openai. The code's default is openai, not anthropic
LLM_MODEL=claude-haiku-4-5    # with anthropic, the code defaults to claude-sonnet-4-6; with openai, gpt-4o
```

Temperature is set to 0, except for the Opus models listed in the code, which don't accept it. The research compared three
Claude models on the 15 controlled scenarios and recommends Haiku 4.5 (Chapter 11). Those results come from the
repository's committed files; this book didn't re-run them, because no API key was used.

## What happens when the model can't be reached

If the call fails for any reason (no key, no network, a reply that isn't JSON), the agent returns **UNCERTAIN with
confidence 0** and records the error. It never guesses BREAKING or COMPATIBLE. Here is the log from a real run of pull
request A-01 with no API key:

```text
Compliance check for k11-order-service failed: Connection error.
Compliance check for k11-payment-service failed: Connection error.
Uncertainty classification failed for k11-order-service: Connection error.
Uncertainty classification failed for k11-payment-service: Connection error.
```

That failure mode is safe: as the next sections show, two UNCERTAIN consumers at confidence 0 push the run to human review.
It also means **without a model, every change that reaches a consumer goes to a person**, including harmless ones. In this
book's run, A-08 (adding an optional response field) went to human review for exactly this reason.

## Confidence, and when "compatible" isn't trusted

After Phase 3, `aggregate_confidence` combines the confidence of every agent that reported one:

- the dependency-graph agent, with a fixed confidence: 0.92 if consumers were found, 0.85 if the graph loaded and there were
  none, 0.50 if it didn't load, 0.40 on an error;
- each compliance agent, `contract_compliance_agent:<consumer>`.

```text
uncertainty_score = 0.7 × (1 − mean confidence) + 0.3 × variance
```

(The variance is the sample variance, and is 0 when there's only one score.) It is labelled **LOW** below 0.20,
**MEDIUM** below `UNCERTAINTY_THRESHOLD` (0.35) and **HIGH** otherwise. A drift floor (Chapter 4) can raise it.

Checked against the real runs:

| Run | Confidences | Mean | Variance | Uncertainty |
|---|---|---|---|---|
| A-01, no model | graph 0.92, order 0.0, payment 0.0 | 0.3067 | 0.2821 | 0.7 × 0.6933 + 0.3 × 0.2821 = **0.570** (HIGH) |
| A-13, no consumers | graph 0.85 | 0.85 | 0 | 0.7 × 0.15 = **0.105** (LOW) |

**Verdict downgrade.** When uncertainty is HIGH, any consumer judged COMPATIBLE with a confidence below
`CONFIDENCE_DOWNGRADE_THRESHOLD` (0.50) is changed to UNCERTAIN, and its reasoning is prefixed
`[Downgraded COMPATIBLE → UNCERTAIN …]`. A shaky "all clear" can't quietly pass the gate.

## Transitive consumers and depth decay

A consumer *N* hops away has its confidence multiplied by `DEPTH_DECAY ^ (N − 1)` before aggregation, so distant
consumers raise uncertainty. Its original confidence is kept in `compliance_results` for reviewers.

!!! note "The default decay is 1.0, not 0.70"
    The paper and `docs/eval_transitive.md` describe `DEPTH_DECAY = 0.70`. In the code, `DEPTH_DECAY` is read from the
    environment and **defaults to 1.0**, which means no decay. `.env.example` doesn't mention it. Set
    `DEPTH_DECAY=0.70` to get the behaviour the transitive evaluation describes.

## The research features

Five further features were added for the calibration study described in `docs/Evaluation_CalibrationStudy.md`. They switch
on by default (`CALIBRATION_ENABLED=true`) and stay inactive until enough history has been collected:

| Feature | What it does | Becomes active when |
|---|---|---|
| Calibration log | Records every consumer's confidence and verdict in `calibration.db` | Immediately |
| Recalibration (`POST /calibration/recalibrate`) | Fits per-agent isotonic or Platt models from labelled outcomes | You call it, with labelled runs |
| Correlation-aware aggregation | Replaces the plain mean with a precision-weighted mean that discounts agents that agree with each other | At least `CORR_MIN_RUNS` (10) runs with ground truth |
| Conformal threshold | Replaces the 0.35 uncertainty threshold with one fitted to past mistakes, with a stated bound on missed errors | At least `CONFORMAL_MIN_WRONG` (10) runs with a wrong verdict |
| Uncertainty classification | Asks the LLM whether a low-confidence verdict is down to missing data or unclear scope, for the reviewer | Any low-confidence verdict, if a model is reachable |

On a new installation, none of the adaptive features change a verdict: they need history first. Appendix B lists their
endpoints.
