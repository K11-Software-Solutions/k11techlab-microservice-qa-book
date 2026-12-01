# Copyright 2026 Kavita Jadhav / K11 Software Solutions. Licensed under the Apache License, Version 2.0.
"""Send one signed pull_request webhook to the real FastAPI app (in-process) and print
what /runs/{run_id} returns. Uses scratch databases. No GitHub token: GitHub reads are
anonymous (public repos), and issue filing is skipped by the app when no token is set.

    python <this file> <repo root> <owner/repo> <pr number> <graph db> <registry db> [approve]

With "approve", it then calls POST /hitl/approve/{run_id} and prints the run again.
"""
import hashlib, hmac, json, os, sys, time

repo_root, full_repo, pr_number, graph_db, registry_db = sys.argv[1:6]
os.environ.update({
    "GITHUB_WEBHOOK_SECRET": "manual-test-secret",
    "GRAPH_STORE_DB": graph_db,
    "CONTRACT_REGISTRY_DB": registry_db,
    "CALIBRATION_ENABLED": "false",
})
os.environ.pop("GITHUB_TOKEN", None)
sys.path.insert(0, repo_root)
os.chdir(repo_root)

import httpx
from fastapi.testclient import TestClient
from api.webhook import app

pr = httpx.get(f"https://api.github.com/repos/{full_repo}/pulls/{pr_number}", timeout=30).json()
payload = json.dumps({
    "action": "opened",
    "pull_request": {"number": int(pr_number),
                     "head": {"sha": pr["head"]["sha"]},
                     "base": {"sha": pr["base"]["sha"], "ref": pr["base"]["ref"]}},
    "repository": {"full_name": full_repo},
}).encode()
sig = "sha256=" + hmac.new(b"manual-test-secret", payload, hashlib.sha256).hexdigest()

client = TestClient(app)
bad = client.post("/webhook/github", content=payload,
                  headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": "sha256=wrong"})
print("bad signature ->", bad.status_code, bad.json())

t0 = time.perf_counter()
r = client.post("/webhook/github", content=payload,
                headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": sig,
                         "Content-Type": "application/json"})
print("webhook ->", r.status_code, r.json())
run_id = r.json()["run_id"]
# TestClient runs background tasks before returning, so the run is finished here.
print(f"elapsed {time.perf_counter() - t0:.1f}s")
print(json.dumps(client.get(f"/runs/{run_id}").json(), indent=2, default=str))

if len(sys.argv) > 6 and sys.argv[6] == "approve":
    a = client.post(f"/hitl/approve/{run_id}", json={"decision": "approve", "reviewer": "qa-lead", "comment": "consumers will migrate"})
    print("approve ->", a.status_code, a.json())
    import time as _t; _t.sleep(5)
    after = client.get(f"/runs/{run_id}").json()
    print("after approve: status", after["status"], "| verdict", (after["summary"] or {}).get("overall_verdict"),
          "| report:", (after["final_report"] or "")[:1500])
