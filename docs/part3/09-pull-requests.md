# 9. Running it on a pull request

The system is driven by GitHub's `pull_request` webhook. This chapter shows three ways to use it, from a laptop to a real
repository, and what each run really produced.

## How a run starts

`POST /webhook/github` (`api/webhook.py`):

1. If `GITHUB_WEBHOOK_SECRET` is set, checks the `X-Hub-Signature-256` HMAC. A wrong signature gets `401 Invalid signature`.
2. Ignores any event that isn't `pull_request` (`{"status":"ignored","event":"ping"}`) and any action other than
   `opened`, `synchronize` or `reopened`.
3. Creates a run ID, answers at once with `{"run_id": …, "status": "dispatched"}`, and runs the pipeline in the background.

From the payload it uses only `pull_request.number`, `pull_request.head.sha`, `pull_request.base.sha`,
`pull_request.base.ref` and `repository.full_name`. Everything else, including the changed files, is fetched from GitHub.

## Way 1: in-process, for trying it out

`tools/run_webhook_once.py` in this book's repository sends one correctly signed webhook for a real pull request to the
real FastAPI app, in-process (FastAPI's `TestClient`, so no server or tunnel), then prints `/runs/{run_id}`. It uses
separate database files and refuses to use a GitHub token, so it can't file issues.

Build the evaluation graph first (the replay script in Appendix C does it, or register the edges from Chapter 5), then:

```bash
cd k11techlab-microservice-qa-system
LLM_PROVIDER=anthropic LLM_MODEL=claude-haiku-4-5 \
python ../k11techlab-microservice-qa-book/tools/run_webhook_once.py . \
       K11-Software-Solutions/k11-user-service 37 graph_a.db registry.db
```

Pull request [#37](https://github.com/K11-Software-Solutions/k11-user-service/pull/37) is scenario A-01: it removes
`GET /api/v2/users/{id}`. No API key was set. The output, with the drift block shortened:

```text
bad signature -> 401 {'detail': 'Invalid signature'}
webhook -> 200 {'run_id': 'e1e84521-9f1c-4b4c-b4ea-70151c3f4643', 'status': 'dispatched', 'pr': 37, 'repo': 'K11-Software-Solutions/k11-user-service'}
elapsed 8.1s
```

```json
{
  "run_id": "e1e84521-9f1c-4b4c-b4ea-70151c3f4643",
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
  "final_report": null,
  "uncertainty_score": 0.57,
  "uncertainty_verdict": "HIGH",
  "effective_n_agents": null,
  "verdicts_downgraded": 0,
  "drift_report": { "service": "k11-user-service", "change_count": 0, "drift_level": "LOW", "uncertainty_floor": 0.0, "…": "…" },
  "error": null
}
```

What happened, phase by phase:

| Phase | Result |
|---|---|
| 1 | `openapi.yaml` changed; 1 breaking change: `GET /api/v2/users/{id}` removed (critical) |
| 2 | 3 services downstream; 2 match the removed endpoint (order, payment); impact score 0.4225 (Chapter 5 works it out) |
| 3 | No model reachable: both consumers UNCERTAIN at confidence 0 |
| Gate | Uncertainty 0.570 ≥ 0.35: paused for human review |

The same command on two more pull requests:

| Pull request | Change | Result | Time |
|---|---|---|---|
| user-service [#42](https://github.com/K11-Software-Solutions/k11-user-service/pull/42) (A-08) | Optional `preferences_url` added to the response | Not breaking, but the changed endpoint has 2 consumers, so Phase 3 ran; with no model both were UNCERTAIN; uncertainty 0.570; **paused** (impact score 0.0875) | 6.4 s |
| notification-svc [#9](https://github.com/K11-Software-Solutions/k11-notification-svc/pull/9) (A-13) | `GET /api/v1/notifications/{id}` removed | 1 breaking change, **no consumers**: no LLM calls, uncertainty 0.105, **COMPATIBLE**, report written (Chapter 10) | 1.1 s |

These three runs show the full range: the graph turns a "breaking" spec change into COMPATIBLE when nobody calls the
endpoint (A-13), and the uncertainty gate catches everything the model couldn't judge (A-01, A-08). With an API key, A-01
and A-08 would get real verdicts; the committed results for those scenarios are in Chapter 11.

## Way 2: a local server

```bash
uvicorn api.webhook:app --port 9001
```

```bash
curl http://127.0.0.1:9001/health
curl -X POST http://127.0.0.1:9001/webhook/github -H "X-GitHub-Event: ping" -d '{}'
curl http://127.0.0.1:9001/runs/nope
```

```text
{"status":"ok","service":"k11techlab-microservice-qa-pipeline"}
{"status":"ignored","event":"ping"}
{"detail":"Run nope not found"}
```

(That `ping` was accepted without a signature because no secret was set: see Chapter 8.) To send a pull request, sign the
JSON body with your secret. The README's quick start shows how in Python:

```python
import hmac, hashlib, json, requests
payload = json.dumps({"action": "opened",
    "pull_request": {"number": 37, "head": {"sha": "<head sha>"}, "base": {"sha": "<base sha>", "ref": "main"}},
    "repository": {"full_name": "K11-Software-Solutions/k11-user-service"}}).encode()
sig = "sha256=" + hmac.new(b"<your secret>", payload, hashlib.sha256).hexdigest()
r = requests.post("http://localhost:9001/webhook/github", data=payload,
                  headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": sig,
                           "Content-Type": "application/json"})
print(r.json())
```

!!! note "Two fixes to the README's snippet"
    The README's version omits the `X-GitHub-Event: pull_request` header, so the server answers
    `{"status": "ignored", "event": ""}`, and its payload has no `base.ref`, which the server reads. Both are added above.
    `requests` isn't in `requirements.txt`; `pip install requests` or use `httpx`, which is.

Then poll `GET /runs/<run_id>` until `status` is no longer `running`.

## Way 3: a real repository

1. Run the server somewhere GitHub can reach it. The registration script suggests `ngrok http 9001` for a trial.
2. In each provider repository: **Settings → Webhooks → Add webhook**. Payload URL `https://<host>/webhook/github`,
   content type `application/json`, your `GITHUB_WEBHOOK_SECRET`, and the **Pull requests** event only.
3. Set `GITHUB_TOKEN` to a token that can read the repositories and, if you want issues filed, create issues in the provider
   and consumer repositories.
4. Open a pull request that changes `openapi.yaml`.

Every repository that sends the webhook is analysed: there is no allow-list (`MONITORED_REPOS` isn't read). Runs are kept in
memory, so a restart loses them.

## In CI

There is **no GitHub Action or CI command** for this system, and the pipeline doesn't post a status check or a pull-request
comment. Its outputs are the `/runs` API, GitHub issues in the affected repositories, and Slack. To make it block a merge,
you would have to add something that reads `/runs/{run_id}` and fails a check, which the system doesn't provide.

For deterministic, consumer-aware contract checks that do run in CI and feed a merge decision, use the K11 API Contract QA
tool with the K11 Release Gate (Chapter 14).
