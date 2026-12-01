# A. Command reference

All commands run from the root of the system's repository, with its virtual environment active. On Windows, set
`PYTHONIOENCODING=utf-8` first.

## Running the system

| Command | Does |
|---|---|
| `pip install -r requirements.txt` | Installs the pipeline's dependencies |
| `python -m pytest -q` | Runs the 266 unit and integration tests (no network or key needed for the mocked parts) |
| `python scripts/register_real_services.py` | Writes the services and edges in its lists to `GRAPH_STORE_DB`, and baseline contracts to `CONTRACT_REGISTRY_DB` (needs `GITHUB_TOKEN` for the contracts) |
| `uvicorn api.webhook:app --port 9001` | Starts the webhook server |

## Research evaluation scripts

| Command | Does | Safe to run? |
|---|---|---|
| `python scripts/run_phase_b_eval.py --dry-run --out <file>` | B1 on the 59 labelled open-source pull requests; reads from GitHub only | Yes. Without `--out` it overwrites `eval/results_phase_b.json` |
| `python scripts/run_phase_b_eval.py` | The same through a running pipeline server (B3) | Needs the server; files issues only if consumers break and a token is set |
| `python scripts/find_external_prs.py --discover` | Searches the open-source projects again and writes the merged list back to `eval/phase_b_candidates.json` | Changes a committed file: run it on a copy |
| `python scripts/find_external_prs.py --summary` | Prints the candidate breakdown | Yes |
| `python scripts/run_phase_a_eval.py` | The 15 controlled scenarios, end to end | **No, unless it's your organisation**: it creates branches and pull requests in the `K11-Software-Solutions` demo repositories, needs a token with write access and a model key, and overwrites `eval/results_phase_a.json` |
| `python scripts/run_ablation.py --model <m> --provider anthropic` | Phase A under another model | Same as above |
| `python scripts/run_ablation.py --compare` | Prints the committed ablation table | Yes |
| `python scripts/run_transitive_eval.py` | The transitive scenarios | Same caution as Phase A |

## This book's tools

From the [book's repository](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-book/tree/main/tools). Both are read-only towards GitHub.

| Command | Does |
|---|---|
| `python tools/replay_phase_a.py <system repo> <new graph db> <out json>` | Builds the Phase A topology in a new database and replays B1 and B2 on the 15 real evaluation pull requests (Appendix C) |
| `python tools/run_webhook_once.py <system repo> <owner/repo> <pr> <graph db> <registry db> [approve]` | Sends one signed webhook to the real app in-process and prints `/runs`; with `approve`, also calls `/hitl/approve` and prints the run again |
