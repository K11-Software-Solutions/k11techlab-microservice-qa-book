# Copyright 2026 Kavita Jadhav / K11 Software Solutions. Licensed under the Apache License, Version 2.0.
"""Replay the 15 Phase A scenarios through the B1 (diff only) and B2 (graph + diff)
tiers, using the eval PRs that already exist on GitHub. Read-only: creates nothing.

Run from the system repo root with its venv:
    python <this file> <repo root> <scratch graph db> <out json>
"""
import asyncio, base64, json, os, sys, time

repo_root, graph_db, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, repo_root)
os.environ["GRAPH_STORE_DB"] = graph_db

import httpx
from analyzer.contract_extractor import extract_contract
from contracts.diff import diff_contracts
from graph.dependency_graph import ConsumptionEdge, ServiceNode
from graph.graph_store import GraphStore
from graph.consumer_finder import find_affected_consumers

ORG = "K11-Software-Solutions"
TOKEN = os.getenv("GITHUB_TOKEN", "")
H = {"Accept": "application/vnd.github+json"}
if TOKEN:
    H["Authorization"] = f"Bearer {TOKEN}"

# Phase A topology exactly as documented in docs/eval5.md
SERVICES = ["k11-user-service", "k11-order-service", "k11-payment-service", "k11-notification-svc"]
EDGES = [
    ("k11-order-service", "k11-user-service", "/api/v2/users/{id}", ["GET"], "high"),
    ("k11-payment-service", "k11-user-service", "/api/v2/users/{id}", ["GET"], "critical"),
    ("k11-payment-service", "k11-order-service", "/api/v1/orders/{id}", ["GET"], "critical"),
    ("k11-notification-svc", "k11-user-service", "/api/v2/users/{id}/contact", ["GET"], "medium"),
    ("k11-notification-svc", "k11-order-service", "/api/v1/orders/{id}", ["GET"], "medium"),
]


async def gh(client, path, **params):
    r = await client.get(f"https://api.github.com{path}", headers=H, params=params)
    r.raise_for_status()
    return r.json()


async def spec(client, repo, sha):
    d = await gh(client, f"/repos/{ORG}/{repo}/contents/openapi.yaml", ref=sha)
    return base64.b64decode(d["content"]).decode("utf-8")


async def main():
    if os.path.exists(graph_db):
        os.remove(graph_db)
    async with GraphStore(graph_db) as store:
        for s in SERVICES:
            await store.add_service(ServiceNode(name=s, repo=f"{ORG}/{s}"))
        for c, p, ep, m, crit in EDGES:
            await store.record_consumption(ConsumptionEdge(c, p, ep, m, crit))
    async with GraphStore(graph_db) as store:
        graph = await store.load_graph()

    committed = json.load(open(os.path.join(repo_root, "eval", "results_phase_a.json")))["results"]
    rows = []
    async with httpx.AsyncClient(timeout=30) as client:
        for c in committed:
            sid, repo = c["scenario_id"], c["repo"]
            prs = await gh(client, f"/repos/{ORG}/{repo}/pulls", state="open", per_page=100)
            pr = next(p for p in prs if p["title"].startswith(f"eval({sid})"))
            head_sha, base_sha = pr["head"]["sha"], pr["base"]["sha"]
            t0 = time.perf_counter()
            head = extract_contract("openapi.yaml", await spec(client, repo, head_sha), repo, f"{ORG}/{repo}", head_sha)
            base = extract_contract("openapi.yaml", await spec(client, repo, base_sha), repo, f"{ORG}/{repo}", base_sha)
            diff = diff_contracts(base, head)
            b1 = "BREAKING" if diff and diff.breaking else "COMPATIBLE"
            if not diff or not diff.breaking:
                b2, consumers = "COMPATIBLE", []
            else:
                found = find_affected_consumers(graph, repo, [x.endpoint for x in diff.changes])
                consumers = sorted(x.consumer for x in found if x.consuming_endpoints)
                b2 = "BREAKING" if consumers else "COMPATIBLE"
            rows.append({
                "scenario_id": sid, "repo": repo, "pr": pr["number"], "ground_truth": c["ground_truth"],
                "b1": b1, "b2": b2, "committed_b1": c["b1_diff_only"], "committed_b2": c["b2_graph_no_llm"],
                "committed_b3": c["verdict"],
                "breaking_changes": [x.description for x in (diff.breaking if diff else [])],
                "b2_consumers": consumers, "ms": round((time.perf_counter() - t0) * 1000),
            })

    def metrics(key):
        tp = sum(r[key] == "BREAKING" and r["ground_truth"] == "BREAKING" for r in rows)
        fp = sum(r[key] == "BREAKING" and r["ground_truth"] == "COMPATIBLE" for r in rows)
        tn = sum(r[key] == "COMPATIBLE" and r["ground_truth"] == "COMPATIBLE" for r in rows)
        fn = sum(r[key] == "COMPATIBLE" and r["ground_truth"] == "BREAKING" for r in rows)
        return {"TP": tp, "FP": fp, "TN": tn, "FN": fn}

    out = {"rows": rows, "b1": metrics("b1"), "b2": metrics("b2")}
    json.dump(out, open(out_path, "w"), indent=1)
    print(f"{'ID':5} {'PR':>4} {'GT':10} {'B1':10} {'B2':10} {'same as committed'}")
    for r in rows:
        same = r["b1"] == r["committed_b1"] and r["b2"] == r["committed_b2"]
        print(f"{r['scenario_id']:5} {r['pr']:>4} {r['ground_truth']:10} {r['b1']:10} {r['b2']:10} {'yes' if same else 'NO'}")
    print("B1", out["b1"])
    print("B2", out["b2"])


asyncio.run(main())
