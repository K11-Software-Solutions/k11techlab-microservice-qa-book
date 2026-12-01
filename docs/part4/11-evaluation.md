# 11. Evaluation results and how they were measured

The repository's description sums the evaluation up as **100% precision and recall across 74 evaluated changes: 15
controlled scenarios and 59 real-world open-source pull requests**. That is accurate, and it combines two different
measurements. This chapter takes them apart, says what each one measured and how it was labelled, and reports what happened
when they were re-run for this book.

## The evaluation at a glance

The paper reports four phases plus a model comparison. The repository's reports call the first two "Phase A" and "Phase B".

| Phase (paper) | Repo name | What | Size | Tier measured | Result | Where the numbers live |
|---|---|---|---|---|---|---|
| 1 | Phase A | Controlled scenarios on the K11 demo services | 15 (9 breaking, 6 compatible) | B1, B2, B3 | B3: P = R = 100%, accuracy 93.3% (Sonnet 4.6) | `eval/results_phase_a.json`, `docs/eval5.md` |
| 2 | Phase B | Merged pull requests from 4 open-source projects | 59 (6 breaking, 53 compatible) | B1 | P = R = 100% | `eval/results_phase_b.json`, `docs/PhaseB_Final_Eval.md` |
| — | Ablation | Phase 1 scenarios under other models | 15 × 4 runs | B3 | Haiku 4.5: accuracy 100% | `eval/results_ablation_*.json` |
| 3 | Transitive | Consumers two hops away | 8 | B3 | 8 of 8 correct | `eval/results_transitive.json`, `docs/eval_transitive.md` |
| 4 | Drift | Same changes on a stable and a volatile service | 8 | B3 + drift | Reported in the paper | The paper only; no results file in the repository |

So "74 changes, 100%" is **the full pipeline on 15 controlled scenarios** plus **the structural diff alone on 59 open-source
pull requests**. The full pipeline wasn't measured on the open-source pull requests in a meaningful way: those projects
have no consumers in the graph, so it said COMPATIBLE to all 59 (recall 0% on the 6 breaking ones), which the report rightly
calls correct by design.

## How the metrics are counted

A verdict is BREAKING, COMPATIBLE or UNCERTAIN. Precision and recall count only BREAKING and COMPATIBLE verdicts; an
UNCERTAIN verdict is left out of both, but counts as wrong for **accuracy**. That's why the Phase 1 baseline (Sonnet 4.6)
has precision and recall of 100% but accuracy of 93.3%: one scenario, A-02, came back UNCERTAIN. Whether an honest "I'm not
sure" should count against a system is a judgement call; the reports make it visible, which is the right thing to do.

## Phase 1: 15 controlled scenarios

**Setup.** Fifteen pull requests on the K11 demo services, each changing `openapi.yaml` in one way, sent to the running
pipeline as signed webhooks. The pull requests are still open on GitHub, for example
[k11-user-service#37](https://github.com/K11-Software-Solutions/k11-user-service/pull/37) (A-01) to
[#46](https://github.com/K11-Software-Solutions/k11-user-service/pull/46) (A-15). The graph is the five-edge topology in
Chapter 5. **Labels** were set by the author when designing the scenarios; the paper notes they weren't checked by a second
person.

**Committed results** (`eval/results_phase_a.json`, run on 8 June 2026 with Sonnet 4.6):

| Tier | TP | FP | TN | FN | Uncertain | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|---|---|
| B3 full pipeline | 8 | 0 | 6 | 0 | 1 | 100% | 100% | 93.3% |
| B2 graph + diff | 9 | 0 | 6 | 0 | 0 | 100% | 100% | 100% |
| B1 diff only | 9 | 1 | 5 | 0 | 0 | 90% | 100% | 93.3% |

The one B1 false positive is A-13: an endpoint removed from notification-svc that nobody calls. B2 and B3 use the graph and
correctly say COMPATIBLE. That single scenario is the clearest demonstration of why the graph matters.

### Re-run for this book

The B1 and B2 tiers need no model, so `tools/replay_phase_a.py` replays them: it builds the documented topology in a new
database, reads each scenario's real pull request from GitHub, and applies the same B1 and B2 logic as
`scripts/run_phase_a_eval.py`, without creating anything on GitHub (Appendix C).

With the code at `7822c5c`:

```text
ID      PR GT         B1         B2         same as committed
A-01    37 BREAKING   BREAKING   BREAKING   yes
A-02    38 BREAKING   BREAKING   COMPATIBLE NO
A-03    39 BREAKING   BREAKING   BREAKING   yes
A-04    40 BREAKING   BREAKING   BREAKING   yes
A-05    41 BREAKING   BREAKING   BREAKING   yes
A-06    15 BREAKING   BREAKING   BREAKING   yes
A-07    16 BREAKING   BREAKING   COMPATIBLE NO
A-08    42 COMPATIBLE COMPATIBLE COMPATIBLE yes
A-09    43 COMPATIBLE COMPATIBLE COMPATIBLE yes
A-10    17 COMPATIBLE COMPATIBLE COMPATIBLE yes
A-11    10 COMPATIBLE COMPATIBLE COMPATIBLE yes
A-12    44 COMPATIBLE COMPATIBLE COMPATIBLE yes
A-13     9 COMPATIBLE BREAKING   COMPATIBLE yes
A-14    45 BREAKING   BREAKING   BREAKING   yes
A-15    46 BREAKING   BREAKING   BREAKING   yes
B1 {'TP': 9, 'FP': 1, 'TN': 5, 'FN': 0}
B2 {'TP': 7, 'FP': 0, 'TN': 6, 'FN': 2}
```

**B1 reproduces exactly.** **B2 doesn't**: with today's code it misses A-02 and A-07, giving precision 100%, recall 77.8%,
accuracy 86.7%.

Running the same script against the system's **first commit** (`e89db27`, 9 June 2026) gives B2 TP 9, FP 0, TN 6, FN 0,
matching the committed results exactly. The difference is HTTP method filtering (Feature 2, committed later on 9 June).
A-02 and A-07 add a required field to `POST /api/v2/users` and `POST /api/v1/orders`. The evaluation graph records only
`GET` edges, so no registered consumer calls those `POST` endpoints:

- the original code matched consumers by path only, and counted the `GET` consumers of a related path as affected;
- today's code also checks the method, finds no `POST` consumer, and says COMPATIBLE.

Today's answer is the more defensible one *for the graph as registered*; the original answer happened to match the label.
Either way, the lesson for users is the one Chapter 5 draws: register every method your consumers call. The B3 committed
result for A-02 (UNCERTAIN) reflects the same gap, and the "complete graph" ablation below adds the `POST` edges.

### Human review (committed)

Six runs escalated and all six were wide breaks (three or more broken consumers, or two for A-06); none escalated
wrongly. The three that didn't escalate were A-05 and A-07, with one broken consumer each, and A-02, which was uncertain.
The impact-score trigger never fired: the highest score was 0.405.

### Time (committed)

Mean 12.9 s per run with Sonnet 4.6, from 8.1 s (no consumers, no LLM calls) to 25.6 s (A-01, three parallel LLM calls).
These are single runs without repeats, as the paper notes. For comparison, this book's runs without a model took 1.1 s
(A-13) to 8.1 s (A-01), most of it fetching from GitHub.

## Model comparison (committed, not re-run)

The same 15 scenarios, full pipeline, from `eval/results_ablation_*.json` and `eval/results_phase_a.json`:

| Model | TP | FP | TN | FN | Uncertain | Precision | Recall | Accuracy | Escalations (right / wrong) | Mean time |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-sonnet-4-6 (baseline) | 8 | 0 | 6 | 0 | 1 | 100% | 100% | 93.3% | 6 / 0 | 12.9 s |
| **claude-haiku-4-5** | 9 | 0 | 6 | 0 | 0 | 100% | 100% | **100%** | 8 / 0 | **8.9 s** |
| claude-opus-4-8 | 7 | 0 | 6 | 0 | 2 | 100% | 100% | 86.7% | 6 / 0 | 10.9 s |
| sonnet-4-6 + complete graph | 9 | 1 | 5 | 0 | 0 | 90% | 100% | 93.3% | 7 / 1 | 12.8 s |

- **Haiku 4.5** decided A-02 as BREAKING where Sonnet and Opus said UNCERTAIN, giving it the only perfect accuracy. It was
  also the fastest. On this set it's the sensible default, which is the research's recommendation.
- **Opus 4.8** was the most cautious: UNCERTAIN on A-02 and A-07.
- **The complete graph** (with `POST` edges added) fixed A-02 but caused a false positive on A-09, a new endpoint, because
  of the path-only matching of the time. The paper says method filtering, added since, addresses this.
- No model ever called a breaking change COMPATIBLE: there were no false negatives in any run.
- A GPT-4o run was planned and not done (no OpenAI key at the time).

Fifteen scenarios is a small set, and one scenario (A-02) separates the models. Treat the ranking as a reasonable starting
point, not a benchmark.

## Phase 2: 59 open-source pull requests

**Setup.** `scripts/find_external_prs.py` collected up to 15 recent merged pull requests per project that touched a known
OpenAPI or Swagger file in ory/hydra, ory/kratos, grafana/grafana and portainer/portainer (and go-gitea, whose spec is a Go
template and couldn't be parsed, so its 30 were excluded). B1 compared the spec at each pull request's base and head.

**Labels.** This is the most important thing to understand about the 100%. The ground truth for all 59 was **set to B1's
own verdict**, and the 6 BREAKING ones were then inspected by hand and confirmed (an endpoint removed, parameters removed, a
field no longer required). The 53 COMPATIBLE labels were not independently checked. So:

- *6 of 6 breaking changes found, confirmed by a person*: well supported, if small;
- *0 false positives in 53*: means B1 didn't flag them and nobody disagreed, not that an independent reviewer confirmed
  them compatible. And any breaking change B1's rules can't see (for example a new authentication requirement, Chapter 4)
  would have been labelled COMPATIBLE and counted as a true negative.

The paper does describe the labelling; it's worth having in mind whenever the figure is quoted.

### Re-run for this book

```bash
python scripts/run_phase_b_eval.py --dry-run --out run_phase_b_dryrun.json
```

```text
======================================================================
Phase B Eval — DRY RUN (B1 only)
  Total candidates: 89  |  Labelled: 59  |  Errors: 0

  B1_DIFF_ONLY
    P=100.0%  R=100.0%  F1=100.0%  Acc=100.0%
    TP=6  FP=0  TN=53  FN=0  Unc=0

  DOMAIN BREAKDOWN (by b1_verdict)
    auth                 P=100%  R=100%  F1=100%  n=30
    devops               P=100%  R=100%  F1=100%  n=14
    observability        P=100%  R=100%  F1=100%  n=15
======================================================================
```

**Reproduced exactly**, in 37 seconds, fetching every spec version from GitHub again. That confirms the diff engine at
today's commit gives the same verdicts as when the labels were made. Given how the labels were made, it confirms stability,
not independent accuracy.

## Phase 3: transitive consumers (committed, not re-run)

Eight changes to order-service with `k11-notification-svc` now registered as a direct consumer of `GET /api/v1/orders/{id}`
and `k11-analytics-service` two hops away, run with `DEPTH_DECAY=0.70` (`eval/results_transitive.json`):

| Correct | TP | FP | TN | FN | Escalated | Mean time |
|---|---|---|---|---|---|---|
| 8 of 8 | 5 | 0 | 3 | 0 | 2 | 14.2 s |

The verdicts are per pull request. The results file records `analytics_detected_in: 0`: the two-hop consumer was reached and
evaluated, but was never itself judged BREAKING. The paper says so (its limitation L-T1), and also that only one two-hop
path was exercised. So this phase shows that transitive consumers are discovered and dispatched, not that the system catches
breaks two hops away.

## Phase 4: drift (paper only)

The paper reports eight scenarios: four change types on order-service, each under LOW drift (2 recent versions) and CRITICAL
drift (18), and says drift escalated two changes that would otherwise have passed (D-06, an enum change, and D-08, a
description-only change), with no false negatives introduced. The repository has no results file or script for this phase,
so it can't be checked here. Note one difference from the code: the paper describes the drift floor as applying to the
impact score, while the code applies it to the **uncertainty** score (Chapter 4).

## What the evidence supports

| Claim | Support |
|---|---|
| The structural diff finds the breaking OpenAPI changes it has rules for | Strong: 9 of 9 in Phase 1, 6 of 6 hand-checked in Phase 2, both reproduced |
| The graph removes false alarms for endpoints nobody calls | Shown (A-13), reproduced |
| The full pipeline with an LLM gets the 15 controlled scenarios right | Committed results; one scenario was uncertain for two of three models |
| Haiku 4.5 is the best of the three models tested | On one 15-scenario set, single runs |
| No false positives on real open-source changes | Weaker than it sounds: the compatible labels came from the tool itself |
| Breaks two hops away are caught | Not shown |
| It generalises to gRPC, GraphQL and AsyncAPI | Not evaluated; Chapter 4 shows the parsers are thin |
