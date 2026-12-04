# PathForward

PathForward is a fictional Los Angeles County utility-screening demo. It shows preliminary outcomes and referral options. The utility provider determines real eligibility.

## Try the local demo

Create the ignored local database password file with the [PostgreSQL setup](docs/PHASE1.md). With Docker running, start the loopback release from the repository root:

```powershell
docker compose --env-file .env.phase1.local -f compose.yaml -f compose.release.yaml up -d --build --wait
```

Open [the local frontend](http://127.0.0.1:18082). Choose Alex, Jordan, or Sam, confirm or skip fictional answers, and review the screening. Open **Mocked AI extraction examples** to view fixed fictional messages and their labeled mock outputs. Public mode uses structured fictional choices and has no live model calls. [Reviewer walkthrough](docs/REVIEWER_DEMO.md)

## Architecture

React renders adaptive questions and results. FastAPI protects sessions, validates facts, and runs the version-pinned YAML evaluator. PostgreSQL stores revisions and transactional session state, and Alembic manages the schema. Electricity and gas are separate facts. Model suggestions are optional and require confirmation in the development flow. Real-provider policy activation requires human review.

## Measured results and limits

- Static and adaptive structured intake each matched **60/60** frozen reference dispositions, including a **visible** 20-case holdout. They asked **668** and **670** questions respectively. An offline categorical-first experiment asked **668**. Independent evaluation is pending. [Evaluation](docs/EVALUATION.md)
- The local k6 run at 4 virtual users completed **24/24** created sessions with **0/144 HTTP errors**. At 8 users, **25/205 requests** reached the shared public-mode rate limit. These are local measurements. [Performance report](docs/PERFORMANCE.md)
- Gemini live testing awaits confirmed free-tier configuration. OpenAI stays mocked, and the public extraction examples stay mocked. API spend was **$0**. Human policy verification, hosted CI, deployment approval, and participant research are pending. [Progress](docs/PROGRESS.md)

## Development and checks

Use the [development setup](docs/PHASE1.md) and [deployment commands](docs/DEPLOYMENT.md) for backend, browser, and release tests. The legacy wizard is retained only for the local nonpublic configuration. [Security](docs/SECURITY.md) · [Decisions](docs/DECISIONS.md) · [Independent evaluation protocol](docs/INDEPENDENT_EVALUATION.md)
