# Microservice QA System

## Catching Cross-Service Breaks Before Merge

**The K11 Microservice QA manual: cross-repository API contract impact analysis at pull-request time, and what the evidence really shows.**

*Kavita Jadhav · K11 Software Solutions · First edition, November 2026*

---

A pull request removes an endpoint from the user service. Its own tests pass, because its own tests were updated. Three
other services, in three other repositories, still call that endpoint. Nobody finds out until they're deployed together.

The [K11tech Microservice QA System](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system) is built
for that moment. When a pull request changes an API contract, it works out which changes are breaking, walks a
**dependency graph** of the services that consume that API, asks an LLM agent per affected consumer whether *that consumer*
breaks, and stops for a person when the impact is wide or the agents aren't sure.

It is a **research prototype**: the system behind the K11 research paper *Cross-Repository Contract Testing and
Change Impact Analysis in Microservice CI/CD* (Jadhav, IJECS 2026, [doi:10.18535/ijecs.v15i07.5599](https://doi.org/10.18535/ijecs.v15i07.5599)).
It has no releases or package, and it was last changed on 28 June 2026. This manual documents it as it is: how to run it,
how it decides, what its evaluation measured, and where it falls short.

## Who this book is for

- **QA engineers and SDETs** who want to understand cross-repository contract impact analysis well enough to try it, or to
  build the same idea into their own pipeline.
- **Developers and architects** of microservice systems who want to know what a change breaks, and for whom, before merging.
- **Researchers and reviewers** who want to check the paper's numbers. Appendix C re-runs them.

You need Python, Git and a terminal. LangGraph knowledge helps for Part II but isn't required.

## How to read it

| If you want to… | Read |
|---|---|
| Understand the idea | Chapters 1 and 2 |
| Run it on your machine today | Chapter 3, then Chapter 9 |
| Know exactly how a verdict is reached | Part II (Chapters 4 to 7) |
| Judge the evaluation claims | Chapter 11, then Chapter 12 |
| Fix something that isn't working | Chapter 13 |
| Use it alongside the K11 Release Gate | Chapter 14 |

## How this book was checked

Every command and every output in this book was run for real, on Windows 11 with Python 3.11, against commit
[`7822c5c`](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system/commit/7822c5c) of the system:

- the full unit and integration test suite: **266 passed**;
- the diff-only evaluation on **59 real open-source pull requests**, reproduced exactly;
- the diff-only and graph-plus-diff tiers on the **15 controlled scenarios**, replayed against the real evaluation pull
  requests on GitHub;
- the webhook server and the full LangGraph pipeline, end to end, on real pull requests.

One thing could not be run: the LLM consumer-validation tier needs an Anthropic or OpenAI API key, and none was used for
this book. Where that tier matters, the book shows what the pipeline does *without* a reachable model (which is itself
worth knowing), and quotes the repository's committed results, naming the file they come from.

Re-running things turned up differences from the README and the paper. They are reported where they matter, mostly in
Chapters 11 and 12. Where this book and the README disagree, the book shows the command and output it is based on.

## The system in this edition

| Item | Value |
|---|---|
| Repository | [K11-Software-Solutions/k11techlab-microservice-qa-system](https://github.com/K11-Software-Solutions/k11techlab-microservice-qa-system) |
| Commit documented | `7822c5c` (28 June 2026) |
| Licence | Apache 2.0 |
| Demo services | [k11-user-service](https://github.com/K11-Software-Solutions/k11-user-service), [k11-order-service](https://github.com/K11-Software-Solutions/k11-order-service), [k11-payment-service](https://github.com/K11-Software-Solutions/k11-payment-service), [k11-notification-svc](https://github.com/K11-Software-Solutions/k11-notification-svc), [k11-analytics-service](https://github.com/K11-Software-Solutions/k11-analytics-service) |
| Paper | Jadhav, K. (2026). *Cross-Repository Contract Testing and Change Impact Analysis in Microservice CI/CD.* IJECS 15(07). [doi:10.18535/ijecs.v15i07.5599](https://doi.org/10.18535/ijecs.v15i07.5599) |

## About the author

Kavita Jadhav is a quality engineer and the founder of K11 Software Solutions. Her research series on agentic AI for CI/CD
quality assurance covers single-repository quality gates, the detect–fix–learn loop, and (in the paper this system
implements) cross-repository contract impact analysis.

## Licence

This book is licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/):
read it, share it and adapt it with credit, but not commercially. The system it describes is Apache 2.0 licensed.
A companion manual, [Release Readiness Agent: Shipping with Evidence](https://k11-software-solutions.github.io/k11techlab-release-readiness-book/),
covers the K11 QA tools and the Release Gate.
