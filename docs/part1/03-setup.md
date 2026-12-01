# 3. Install and set up

## What you need

| Requirement | Why |
|---|---|
| Python 3.11 | The version the project states and the one used for this book |
| Git | To clone the repository |
| A GitHub token (optional) | Reading public repositories works without one, up to GitHub's anonymous rate limit of 60 requests an hour. **With** a token, the pipeline also files real issues on GitHub (see the warning below) |
| An Anthropic or OpenAI API key (for the full pipeline) | Phase 3's consumer validation. Without one, every consumer comes back UNCERTAIN |

!!! tip "Windows"
    Clone outside folders synced by OneDrive or Dropbox, which can lock files while `pip` installs, and set
    `PYTHONIOENCODING=utf-8` so the scripts' Unicode output (arrows, ticks) prints instead of crashing the console.

## Install

```bash
git clone https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system
cd k11techlab-microservice-qa-system
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` sets minimum versions only (`langgraph>=0.2.0` and so on), so you get the latest releases. This book
was checked with:

| Package | Version |
|---|---|
| langgraph | 1.2.24 |
| langchain-core | 1.8.5 |
| langchain-anthropic | 1.7.13 |
| langchain-openai | 1.8.5 |
| fastapi | 0.165.0 |
| networkx | 3.6.1 |
| httpx | 0.29.0 |

## Check the install: run the tests

```bash
python -m pytest -q
```

```text
........................................................................ [ 27%]
........................................................................ [ 54%]
........................................................................ [ 81%]
..................................................                       [100%]
266 passed in 9.44s
```

The tests need no network, API key or database: they use in-memory graphs and fake LLMs. pytest-asyncio prints a
deprecation warning about `asyncio_default_fixture_loop_scope`; it's harmless.

## Configure

```bash
cp .env.example .env
```

The webhook server and scripts load `.env` automatically. The settings that matter to get started:

```ini
LLM_PROVIDER=anthropic            # the code's default is openai, so set this explicitly
LLM_MODEL=claude-haiku-4-5        # the research's recommended model
ANTHROPIC_API_KEY=...
GITHUB_WEBHOOK_SECRET=...         # leave empty and signatures are NOT checked
GRAPH_STORE_DB=dependency_graph.db
CONTRACT_REGISTRY_DB=contract_registry.db
```

Chapter 8 lists every setting, and which ones in `.env.example` the code doesn't actually read.

!!! warning "A GitHub token means real issues"
    When a run ends with BREAKING consumers and `GITHUB_TOKEN` is set, Phase 4 opens an issue titled
    `[Cross-Repo Impact] PR #… breaks …` in the provider's repository **and** in each broken consumer's repository. That's
    the intended behaviour in production. While you're experimenting against repositories you don't want issues in, leave
    `GITHUB_TOKEN` unset: reading public repositories still works, and the log says
    `GITHUB_TOKEN not set — cannot file issue`.

!!! warning "The committed databases"
    The repository includes `dependency_graph.db` and `contract_registry.db` from the research runs. The graph in it is
    **not** the topology described in the README: it mixes an early example topology (`user-service`, `gateway-service`,
    …) with the K11 demo services, and some edges differ from the README's table. Point `GRAPH_STORE_DB` and
    `CONTRACT_REGISTRY_DB` at new files for your own work.

## Register your services and consumers

The graph is built by `scripts/register_real_services.py`. Edit its `SERVICES`, `EDGES` and `CONTRACT_PATHS` lists for your
system, then run it. Here it is, unedited, against new database files (a token was set so it could fetch the baseline
contracts):

```bash
GRAPH_STORE_DB=graph.db CONTRACT_REGISTRY_DB=registry.db python scripts/register_real_services.py
```

```text
=== K11tech Microservice QA — Real Service Registration ===

Building dependency graph (graph.db)...
  + service: k11-user-service  (K11-Software-Solutions/k11-user-service)
  + service: k11-order-service  (K11-Software-Solutions/k11-order-service)
  + service: k11-payment-service  (K11-Software-Solutions/k11-payment-service)
  + service: k11-notification-svc  (K11-Software-Solutions/k11-notification-svc)
  + service: k11-analytics-service  (K11-Software-Solutions/k11-analytics-service)
  + edge:    k11-order-service → k11-user-service  /api/v2/users/{id}
  + edge:    k11-payment-service → k11-user-service  /api/v2/users/{id}
  + edge:    k11-payment-service → k11-order-service  /api/v1/orders/{id}
  + edge:    k11-payment-service → k11-order-service  /api/v1/orders
  + edge:    k11-notification-svc → k11-user-service  /api/v2/users/{id}/contact
  + edge:    k11-analytics-service → k11-notification-svc  /api/v1/notifications/{id}

Seeding contract registry (registry.db)...
  + registered: k11-user-service
  ...
  + baseline contract: k11-user-service  v1.0.0  (4 endpoints)
  + baseline contract: k11-order-service  v1.0.0  (4 endpoints)
  + baseline contract: k11-payment-service  v1.0.0  (2 endpoints)
  + baseline contract: k11-notification-svc  v1.0.0  (2 endpoints)
  + baseline contract: k11-analytics-service  v1.0.0  (3 endpoints)

✅ Registration complete.
   Services: 5
   Edges:    6
```

!!! danger "Six edges registered, five stored"
    The graph holds **one edge per consumer–provider pair**. The two `k11-payment-service → k11-order-service` edges
    (`GET /api/v1/orders/{id}` and `POST /api/v1/orders`) collapse into one, and the second wins. Loading `graph.db`
    afterwards shows 5 edges, and payment-service's only recorded use of order-service is `POST /api/v1/orders`. Until this
    is fixed, give each consumer–provider pair a single edge (Chapter 5 shows how the matching works, so you can choose
    the pattern that covers what matters most).

The baseline contracts are only a fallback. Normally Phase 1 reads the base version straight from the pull request's base
commit.

## Start the webhook server

```bash
uvicorn api.webhook:app --port 9001
```

```bash
curl http://127.0.0.1:9001/health
```

```json
{"status":"ok","service":"k11techlab-microservice-qa-pipeline"}
```

Chapter 9 sends it a pull request.
