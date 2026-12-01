# B. HTTP endpoints

All served by `api/webhook.py`. Only `/webhook/github` checks anything about the caller (its signature, when a secret is
set). Keep the server on a private network.

## Pipeline

| Method and path | Body | Returns |
|---|---|---|
| `POST /webhook/github` | A GitHub `pull_request` event; headers `X-GitHub-Event` and `X-Hub-Signature-256` | `{"run_id", "status": "dispatched", "pr", "repo"}`, or `{"status": "ignored", …}`, or `401` |
| `GET /runs/{run_id}` | — | The run record (Chapter 10), or `404` |
| `POST /hitl/approve/{run_id}` | `{"decision": "approve", "reviewer": "…", "comment": "…"}` | `{"run_id", "decision", "status": "resumed"}`. Doesn't actually resume at this commit (Chapter 7) |
| `POST /hitl/reject/{run_id}` | same, with `"reject"` | same |
| `GET /health` | — | `{"status": "ok", "service": "k11techlab-microservice-qa-pipeline"}` |

## Graph and services

| Method and path | Body | Returns |
|---|---|---|
| `POST /services/register` | `{"name", "repo", "contract_path", "team", "slack_channel"}` | `{"status": "registered", "service"}`. Adds a node to the graph (not to the contract registry) |
| `POST /graph/consumption` | `{"consumer", "provider", "endpoint_pattern", "methods": ["GET"], "criticality": "medium"}` | `{"status": "recorded", …}`. Replaces any existing edge between the same pair |

Example:

```bash
curl -X POST http://localhost:9001/graph/consumption -H "Content-Type: application/json" \
  -d '{"consumer": "k11-order-service", "provider": "k11-user-service",
       "endpoint_pattern": "/api/v2/users/{id}", "methods": ["GET"], "criticality": "high"}'
```

(The repository's `docs/graph-model.md` shows this on port 9003, the port in `docker-compose.yml`; use whatever port you
started uvicorn on.)

## Calibration research

These read and write `calibration.db`. On a new installation most return `insufficient_data`.

| Method and path | Does |
|---|---|
| `GET /calibration/stats` | Counts in the calibration log |
| `POST /calibration/resolve` | Supplies ground-truth labels for a run: `{"run_id", "consumer_verdicts": {"<consumer>": "BREAKING"}}` |
| `POST /calibration/fetch-ci-ground-truth` | In the background, labels past runs from consumer CI failures after the provider merged |
| `POST /calibration/recalibrate` | Fits per-agent recalibration models: `{"model_type": "isotonic" \| "platt"}` |
| `GET /calibration/calibrated-confidence?agent=…&raw=…` | Applies a stored model to a raw confidence |
| `GET /calibration/models` | Lists stored models with before and after calibration error |
| `GET /calibration/agent-correlations` | The inter-agent correlation matrix, once 10 labelled runs exist |
| `GET /calibration/conformal-threshold?alpha=0.10` | The fitted uncertainty threshold, once 10 wrong-verdict runs exist |
| `GET /calibration/uncertainty-sources` | Counts of missing-data versus unclear-scope uncertainty |
