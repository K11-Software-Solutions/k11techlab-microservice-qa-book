# C. Reproducing the numbers in this book

Every result in this book can be re-run. This appendix lists what was run, how, and where the output is kept. The book's
repository holds the two scripts in [`tools/`](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-book/tree/main/tools)
and the outputs in [`evidence/`](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-book/tree/main/evidence).

## Environment

| | |
|---|---|
| Machine | Windows 11, Git Bash, `PYTHONIOENCODING=utf-8` |
| Python | 3.11.0 |
| System commit | `7822c5c` (28 June 2026), cloned outside OneDrive |
| Key packages | langgraph 1.2.24, langchain-core 1.8.5, langchain-anthropic 1.7.13, fastapi 0.165.0, networkx 3.6.1 |
| LLM key | none |
| Date | 30 November 2026 |

## What was run

| Result | Command | Output | Chapter |
|---|---|---|---|
| 266 tests pass | `python -m pytest -q` | console | 3 |
| Registration: 6 edges registered, 5 stored | `register_real_services.py` on new database files, then loading the graph | console | 3, 5 |
| B1 on 59 open-source pull requests: TP 6, FP 0, TN 53, FN 0 | `python scripts/run_phase_b_eval.py --dry-run --out run_phase_b_dryrun.json` (with a read-only use of a GitHub token for the rate limit) | `evidence/run_phase_b_dryrun.json` | 11 |
| Phase A, B1 and B2, today's code | `python tools/replay_phase_a.py . graph_a.db replay_phase_a.json` | `evidence/replay_phase_a.json` | 11 |
| Phase A, B1 and B2, first commit | `git worktree add ../msqa-e89db27 e89db27`, then the same script with that folder as the system root | `evidence/replay_phase_a_e89db27.json` | 11 |
| Full pipeline on A-01, A-08, A-13 | `python tools/run_webhook_once.py . K11-Software-Solutions/<repo> <pr> graph_a.db registry.db` | console (quoted in the chapters) | 9, 10 |
| The approve endpoint doesn't resume | `run_webhook_once.py … approve`, then the same steps directly against the compiled graph | console | 7 |
| Resuming with `Command(resume=…)` produces the report | a short script compiling `microservice_builder` with `MemorySaver` | console | 7, 10 |
| Format support (gRPC, GraphQL, AsyncAPI) and file-name detection | `extract_contract` and `diff_contracts` on small hand-written contracts | console | 4 |
| Server start and endpoints | `uvicorn api.webhook:app --port 9001`, then `curl` | console | 3, 9 |

## Replaying Phase A

`tools/replay_phase_a.py` does, in order:

1. creates a new SQLite graph with the four services and five `GET` edges of `docs/eval5.md`;
2. reads `eval/results_phase_a.json` for each scenario's ID, repository and label;
3. finds the scenario's **open** pull request on GitHub by its title prefix (`eval(A-01)` …), and takes its head and base
   commits;
4. fetches `openapi.yaml` at both commits and computes B1 (any breaking change) and B2 (any breaking change that a registered
   consumer matches, through `find_affected_consumers`), exactly as `scripts/run_phase_a_eval.py` defines them;
5. prints a table, the confusion counts, and writes the JSON.

It creates nothing on GitHub. Set `GITHUB_TOKEN` (read access is enough) to avoid the anonymous rate limit.

```bash
cd k11techlab-microservice-qa-system
python ../k11techlab-microservice-qa-book/tools/replay_phase_a.py . graph_a.db replay_phase_a.json
```

Some evaluation pull requests have older, closed duplicates (the scenarios were re-run several times). The script uses the
open ones, which are the ones from the final run.

## What wasn't reproduced, and why

| Result | Why not | Source quoted |
|---|---|---|
| B3 on Phase A (Sonnet, Haiku, Opus, complete graph) | Needs a model API key; and the original script creates pull requests in the demo repositories | `eval/results_phase_a.json`, `eval/results_ablation_*.json` |
| Transitive phase | Needs a key and creates pull requests | `eval/results_transitive.json` |
| Drift phase | No script or results in the repository | The paper |
| Latency with a model | Needs a key | `docs/eval5.md` |

With a key, the cheapest way to see real B3 verdicts is `tools/run_webhook_once.py` on the existing evaluation pull
requests, with `ANTHROPIC_API_KEY` set. Leave `GITHUB_TOKEN` unset (the script removes it anyway), or Phase 4 would file
issues in the demo repositories for every BREAKING consumer.
