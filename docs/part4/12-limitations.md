# 12. Limitations

Everything here was found by running the system or reading its code at commit `7822c5c`. Each item says what happens, why,
and what to do about it. Several are small fixes; they're listed as they are today so you aren't surprised.

## Things that don't work as documented

| Limitation | What happens | Workaround or fix |
|---|---|---|
| **Resuming after human review** | `/hitl/approve` and `/hitl/reject` answer "resumed", but the pipeline restarts from Phase 1 and pauses again; no report is produced | Fix `api/webhook.py` to resume with `Command(resume={…})` (Chapter 7). Until then, decide outside the system |
| **Paused runs say BREAKING** | A run paused for any reason (including uncertainty) reports `overall_verdict: BREAKING` | Read `hitl_required`, `hitl_reason` and `breaking_consumers` (Chapter 10) |
| **One edge per consumer–provider pair** | Registering a second endpoint for the same pair replaces the first, silently | One edge per pair, choosing the most important endpoint (Chapter 5) |
| **Human-review thresholds in `.env`** | `IMPACT_HITL_THRESHOLD` and `BREAKING_CONSUMER_HITL_COUNT` are ignored | Edit the constants in `analyzer/impact_scorer.py` |
| **`LLM_PROVIDER` default** | The code defaults to `openai` | Set `LLM_PROVIDER=anthropic` explicitly |
| **`DEPTH_DECAY` default** | 1.0 (no decay), not the 0.70 the paper describes | Set `DEPTH_DECAY=0.70` |
| **Docker Compose** | `docker-compose.yml` builds from `Dockerfile.mcp`, which isn't in the repository | Run with `uvicorn` (Chapter 3) |
| **MCP servers** | Not used by the pipeline, and with `fastmcp` 4.2.6 (the version `fastmcp>=0.4.0` installs today) they fail on import: `'FastMCP' object has no attribute 'get_asgi_app'` | Not needed to run the system |
| **Storing new contract versions** | The pipeline stores each new contract through the unused MCP server, so it never reaches the registry; drift detection then sees no history | Store versions yourself (the registration script does once), or change the agent to fall back to SQLite as it does for reads |
| **README webhook snippet** | Missing the `X-GitHub-Event` header (so it's ignored) and `base.ref` | Use the version in Chapter 9 |

## Limits of the approach

**The graph is the ceiling.** The system can only warn about consumers that are registered, using the endpoint and method
that are registered. An unregistered consumer and no consumer look the same: both give COMPATIBLE. Nothing in the system
discovers or checks edges.

**The LLM doesn't see consumer code.** Despite the design notes, the compliance agent is given the consumer's graph edge,
not its source. It reasons about *whether a consumer of this endpoint, with this criticality, breaks*, which is close to what
B2 already knows. The committed results show B2 matching B3 on the controlled set; the LLM's contribution there was mostly
to say UNCERTAIN where the graph was incomplete.

**Without a model, everything reaching a consumer goes to a person.** Each consumer becomes UNCERTAIN at confidence 0, so
uncertainty is high and the gate fires, even for harmless changes (A-08 in Chapter 9). That's a safe failure, but a noisy
one.

**Formats other than OpenAPI are shallow.** gRPC and GraphQL detect only added and removed operations; message and type
field changes are not seen. AsyncAPI documents are parsed as OpenAPI and yield no operations. Authentication changes aren't
detected in any format.

**Contract files must have the standard names.** `openapi.yaml`, `swagger.json` and so on (Chapter 4). Others are ignored
by the pipeline, though the evaluation script handled them.

**One contract file per format per pull request.** Only the first matching file of each format is analysed. A monorepo
pull request touching several services' specs is not handled.

## Limits of the evaluation

Covered in detail in Chapter 11:

- the 74-change headline combines the full pipeline on 15 controlled scenarios with the diff alone on 59 open-source pull
  requests;
- the 53 compatible open-source labels came from the diff tool's own verdicts;
- the controlled labels were set by the author, without a second reviewer;
- with today's code, the graph-plus-diff tier gets 13 of 15 controlled scenarios on the documented graph, not 15;
- latency figures are single runs;
- no two-hop break was demonstrated;
- the drift phase has no results file in the repository.

## Operational limits

- **Runs are in memory.** Restarting the server loses run records and paused runs.
- **No authentication** on any endpoint other than the webhook's signature. Anyone who can reach the server can register
  services, add edges, or approve runs. Keep it on a private network.
- **No signature check without a secret.** If `GITHUB_WEBHOOK_SECRET` is empty, unsigned webhooks are accepted.
- **No allow-list of repositories.** Any repository that sends the webhook is analysed.
- **Unpinned dependencies.** `requirements.txt` sets minimums only; new major versions of LangGraph or LangChain can change
  behaviour. Pin the versions in Chapter 3 if you rely on it.
- **No releases.** There is no version number to report in a bug, only a commit.
