# Microservice QA System: Catching Cross-Service Breaks Before Merge

*The K11 Microservice QA manual*

**Cross-repository API contract impact analysis at pull-request time, and what the evidence really shows.**

Read it free online: **https://k11-software-solutions.github.io/k11techlab-microservice-qa-book/**

This is the manual for the [K11tech Microservice QA System](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system),
a LangGraph multi-agent pipeline that, when a pull request changes a service's API contract, walks a dependency graph of the
services that call it and asks which of them the change will break. It is the research prototype behind
*Cross-Repository Contract Testing and Change Impact Analysis in Microservice CI/CD* (Jadhav, IJECS 2026,
[doi:10.18535/ijecs.v15i07.5599](https://doi.org/10.18535/ijecs.v15i07.5599)).

| Part | Covers |
|---|---|
| I. Foundations | the problem; the system at a glance; installation |
| II. How it works | contract extraction and the breaking-change rules; the dependency graph; LLM consumer validation; the human-review gate |
| III. Running it | configuration; running it on a pull request; reading its output |
| IV. Evidence and limits | the evaluation and how it was measured (and re-run for this book); limitations; troubleshooting; how it fits with the K11 Release Gate |
| Appendices | commands, HTTP endpoints, how to reproduce every number here, glossary |

Every command and output in this book was run for real against commit `7822c5c` of the system (28 June 2026). Where
something couldn't be run (the LLM tier needs an API key), the book says so and quotes the repository's committed results,
naming the file.

## Building

```bash
pip install -r requirements.txt
mkdocs serve                     # http://127.0.0.1:8000
mkdocs build --strict            # the site, failing on any broken link
```

The scripts used to reproduce the evaluation are in [`tools/`](tools/), and their outputs are in [`evidence/`](evidence/).
Appendix C explains how to run them.

## Corrections

If something here disagrees with the system's code, the code is right: please open an issue or a pull request.

## Licence

The text is © 2026 Kavita Jadhav, K11 Software Solutions, licensed under
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (see
[LICENSE](LICENSE)): read, share and adapt it with credit, but not commercially. The system it describes is Apache 2.0
licensed. The scripts in `tools/` are Apache 2.0 licensed, like the system they exercise.
