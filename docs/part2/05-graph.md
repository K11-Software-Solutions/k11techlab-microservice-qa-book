# 5. Phase 2: the dependency graph of consumers

Phase 1 says *what* changed. Phase 2 says *who calls it*. This is the heart of the system: without a graph, the pipeline
can only say that a change is structurally breaking, which is what every spec-diff tool says.

## The model

The graph (`graph/dependency_graph.py`) is a NetworkX directed graph.

- **Nodes** are services: a name (which must equal the repository name without the owner), the repository, a team and a
  Slack channel.
- **Edges** point from **consumer to provider**. `k11-order-service → k11-user-service` means "order-service calls
  user-service".

Each edge carries:

| Property | Example | Used for |
|---|---|---|
| `endpoint_pattern` | `/api/v2/users/{id}` | Which changed endpoints affect this consumer |
| `methods` | `["GET"]` | Filtering out consumers that don't use the changed method |
| `criticality` | `low`, `medium`, `high`, `critical` | The impact score, and ordering |

!!! danger "One edge per pair"
    A directed graph stores one edge between two nodes. Recording a second edge from the same consumer to the same
    provider **replaces** the first:

    ```python
    g.add_consumption(ConsumptionEdge("k11-payment-service", "k11-order-service", "/api/v1/orders/{id}", ["GET"], "critical"))
    g.add_consumption(ConsumptionEdge("k11-payment-service", "k11-order-service", "/api/v1/orders", ["POST"], "critical"))
    ```

    ```text
    k11-payment-service -> k11-order-service {'endpoint_pattern': '/api/v1/orders', 'methods': ['POST'], 'criticality': 'critical'}
    ```

    So a consumer can only be recorded as using **one endpoint pattern** of each provider. If a consumer calls several
    endpoints of the same provider, pick the one whose breakage matters most, and know that changes to the others won't
    reach that consumer.

## The graph used in the evaluation

The 15 controlled scenarios (Chapter 11) used this topology, as documented in `docs/eval5.md`:

```text
k11-order-service     → k11-user-service    /api/v2/users/{id}          GET  high
k11-payment-service   → k11-user-service    /api/v2/users/{id}          GET  critical
k11-payment-service   → k11-order-service   /api/v1/orders/{id}         GET  critical
k11-notification-svc  → k11-user-service    /api/v2/users/{id}/contact  GET  medium
k11-notification-svc  → k11-order-service   /api/v1/orders/{id}         GET  medium
```

```mermaid
flowchart BT
    O[k11-order-service] -->|"GET users/id · high"| U[k11-user-service]
    P[k11-payment-service] -->|"GET users/id · critical"| U
    P -->|"GET orders/id · critical"| O
    N[k11-notification-svc] -->|"GET users/id/contact · medium"| U
    N -->|"GET orders/id · medium"| O
```

The transitive evaluation added `k11-analytics-service → k11-notification-svc` (`GET /api/v1/notifications/{id}`, low), so
analytics is two hops from order-service.

## Finding the affected consumers

`find_affected_consumers` (`graph/consumer_finder.py`) starts from every service that has a path to the provider, then
filters.

**Direct consumers** (one hop) are kept only if their edge matches a changed endpoint on **both** path and method:

- **Path:** same number of segments; literal segments must be equal; two path parameters match whatever their names
  (`{id}` matches `{user_id}`); a literal never matches a parameter. So `/api/v2/users/{id}` doesn't match
  `/api/v2/users/search`, and doesn't match `/api/v2/users/{id}/contact`.
- **Method:** the edge's methods must include the changed endpoint's method. A consumer recorded as `GET` is not affected by
  a change to `POST` on the same path.

**Transitive consumers** (two or more hops) are kept if `TRANSITIVE_VALIDATION_ENABLED` is on (default) and they are at most
`MAX_TRANSITIVE_DEPTH` (default 3) hops away. They are **not** filtered by path or method: every changed endpoint is passed
to them, with the methods and the highest criticality found along the shortest path.

Consumers are then sorted: direct before transitive, then by criticality, most critical first.

For pull request A-01 (remove `GET /api/v2/users/{id}`) on the topology above, two consumers are dispatched to Phase 3:
order-service and payment-service. Notification-svc is a direct consumer, but its edge is `/api/v2/users/{id}/contact`,
which is a different path, so it's correctly left out.

## The impact score

The impact score is a number from 0 to 1 that drives one of the human-review triggers. It is computed in two steps
(`analyzer/impact_scorer.py` and `DependencyGraph.impact_score`).

**Graph score.** For every downstream consumer, add the criticality weight of its edge to the provider if that edge's
pattern appears inside a changed endpoint string, or the other way round, then divide by 10:

| Criticality | Weight |
|---|---|
| critical | 1.0 |
| high | 0.75 |
| medium | 0.5 |
| low | 0.25 |

**Blend.** If there are breaking changes: `0.7 × graph score + 0.3 × weight of the worst breaking change's severity`. If
there are none: `0.5 × graph score`.

Worked through with the three real runs from Chapter 9:

| Pull request | Graph score | Breaking? | Impact score |
|---|---|---|---|
| A-01: remove `GET /api/v2/users/{id}` | order (0.75) + payment (1.0) = 1.75 ÷ 10 = 0.175 | yes, critical | 0.7 × 0.175 + 0.3 × 1.0 = **0.4225** |
| A-08: add an optional response field | 0.175 (same endpoint) | no | 0.5 × 0.175 = **0.0875** |
| A-13: remove an endpoint nobody calls | 0 | yes, critical | 0.7 × 0 + 0.3 × 1.0 = **0.3** |

The score reported by the runs matched each of these figures.

Three things to know about it:

- **It's hard to reach the 0.60 trigger.** The divisor assumes up to ten critical consumers. Removing an endpoint called by
  two critical consumers scores 0.7 × 0.2 + 0.3 = 0.44. In the committed Phase A results, the highest score was 0.405, so
  the impact-score trigger never fired; human review was triggered by the consumer count or by uncertainty instead.
- **The match here is a substring test**, looser than the consumer filter above. It's only used for the score.
- **Impact radius is different from the dispatched consumers.** `impact_radius` counts *every* service with a path to the
  provider, whatever endpoint changed. For A-01 it is 3, although only 2 consumers were dispatched.

## Keeping the graph true

The graph is only as good as what you register. Every edge you're missing is a consumer the system can't warn about, and
the evaluation shows it directly: with no `POST` edges registered, today's code can't tell you that adding a required field
to `POST /api/v2/users` breaks anyone (Chapter 11, scenarios A-02 and A-07).

Ways to keep it current, none of them automated by the system:

- record edges in the same pull request that adds a new client call, using `POST /graph/consumption` (Appendix B);
- generate edges from your API gateway or service-mesh traffic logs;
- review the graph whenever a team adds a service.
