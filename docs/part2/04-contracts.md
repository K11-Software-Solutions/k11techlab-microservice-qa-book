# 4. Phase 1: contracts and the breaking-change rules

Phase 1 answers two questions: *did this pull request change an API contract?* and *which of the changes are breaking?*
It uses no LLM, so the same two contract versions always give the same answer. On its own, this phase is the **B1** tier.

## Finding the contract files

`ContractExtractorAgent` asks GitHub for the list of files changed in the pull request
(`GET /repos/{repo}/pulls/{n}/files`), then keeps the ones whose **file name** marks them as a contract:

| Format | Files recognised |
|---|---|
| OpenAPI / Swagger | `openapi.yaml`, `openapi.yml`, `openapi.json`, `swagger.yaml`, `swagger.yml`, `swagger.json` (in any folder) |
| AsyncAPI | `asyncapi.yaml`, `asyncapi.yml`, `asyncapi.json` |
| gRPC | any `*.proto` |
| GraphQL | any `*.graphql` |

Run against a list of paths:

```python
detect_contract_files(["spec/api.json", "api/swagger.yaml", "openapi.yaml", "docs/openapi-v2.yaml"])
```

```text
{<ContractFormat.OPENAPI: 'openapi'>: ['api/swagger.yaml', 'openapi.yaml']}
```

`spec/api.json` and `openapi-v2.yaml` are **not** picked up. The parser does have a content-sniffing fallback for any
`.json`/`.yaml` file that looks like OpenAPI, but the pipeline only reaches it for files that already passed the name check.
(The 59-pull-request evaluation in Chapter 11 used its own script that knew each repository's spec path, so it wasn't
affected.) If your spec has another name, rename it or add the name to `_OPENAPI_NAMES` in `analyzer/contract_extractor.py`.

If no contract file changed, Phase 1 sets `changed_endpoints` to empty and the pipeline ends there.

## Base and head versions

For each format, the agent takes the **first** matching file, then fetches it at the pull request's head commit and at its
base commit through the GitHub contents API. If the base version can't be fetched (a brand-new file, say), it falls back to
the latest contract stored in the contract registry for that service. The service name is the repository name without the
owner: `K11-Software-Solutions/k11-user-service` → `k11-user-service`. That name must match the node name in the graph.

## The rules

Each endpoint is keyed by method and path (`GET /api/v2/users/{id}`). Base and head endpoints are compared, then each
endpoint present in both is compared field by field (`analyzer/change_detector.py`).

| Change | Breaking? | Severity |
|---|---|---|
| Endpoint removed | yes | critical |
| Endpoint added | no | low |
| Request body field removed | yes | high |
| Request body field type changed | yes | high |
| Request body field became required, or a new required field | yes | high |
| New required path or query parameter | yes | high |
| Parameter removed | yes | high |
| Response field removed (only when both versions declare a response schema) | yes | high |
| Response field type changed | yes | high |
| Response field no longer required (required → optional) | yes | medium |
| Response enum value removed | yes | medium |
| Response enum value added | no | low |
| New optional response field | no | low |
| A success (`2xx`) response code removed | yes | medium |
| Non-success response codes removed, descriptions, examples, version number | not reported | — |

The models also define `auth_scheme_changed` (critical), but no rule in the detector produces it at this commit, so a new
authentication requirement in `securitySchemes` is not reported. A new required **header** parameter is reported, because
headers are parameters.

Two rules are worth understanding:

- **A rename is a removal plus an addition.** Renaming response field `id` to `user_id` (scenario A-03) is reported as
  `id` removed (breaking) and `user_id` added (not breaking).
- **Changing `200` to `202` is "success code removed".** Scenario A-04 is caught because `200` disappeared, not because
  `202` appeared.

`$ref` references are resolved inside the document (up to a fixed depth), so changes in `components/schemas` are seen
through the endpoints that use them.

## Other formats are thinner

OpenAPI gets the full rules. The other formats are parsed far more simply, and this matters if your services speak gRPC,
GraphQL or events. Run for this book:

| Change tested | Format | Reported |
|---|---|---|
| `rpc List` removed from `service Orders` | gRPC | `endpoint_removed`, breaking ✔ |
| `Order.total` changed from `int32` to `string` | gRPC | **nothing** |
| Query field `orders` removed | GraphQL | `endpoint_removed`, breaking ✔ |
| `Order.total` changed from `Int` to `String` | GraphQL | **nothing** (in the same test, only the removal above was reported) |
| Channel `order.cancelled` removed | AsyncAPI 2.6 | **nothing**: the file is parsed as OpenAPI, which reads `paths`, so 0 endpoints are found |

The protobuf and GraphQL parsers extract operation names only (`/Orders/Get`, `/Query/order`), not message or type fields,
so only added and removed operations can be detected. Treat gRPC and GraphQL support as "operation removal only", and
AsyncAPI as not supported, whatever the README's format list says.

## What Phase 1 hands on

| State key | Contents |
|---|---|
| `contract_diff` | Every change: type, breaking or not, endpoint, field, before, after, severity, description |
| `breaking_changes` | The breaking subset |
| `changed_endpoints` | Each changed endpoint, e.g. `{"endpoint": "GET /api/v2/users/{id}"}` |
| `drift_report` | How often this service's contract changed recently (below) |

## Contract drift

After extraction, `detect_drift` counts the distinct contract versions stored in the registry for this service in the last
`DRIFT_WINDOW_DAYS` (30) days and sets a level:

| Distinct versions in the window | Level | Uncertainty floor |
|---|---|---|
| 0–4 | LOW | 0.00 |
| 5–9 | MEDIUM | 0.10 |
| 10–14 | HIGH | 0.25 |
| 15 or more | CRITICAL | 0.40 |

The floor is applied later to the **uncertainty score** (Chapter 6): a CRITICAL service's uncertainty can't drop below
0.40, which is above the default human-review threshold of 0.35, so every change to it goes to a person. Drift only counts
versions that reached the registry, and the pipeline's attempt to store each new version goes through the unused MCP
server and fails (Chapter 2). In practice, then, drift only sees versions stored some other way, for example by the
registration script.
