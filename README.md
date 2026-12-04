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

```mermaid
flowchart LR
    React[React fictional demo] --> API[FastAPI structured session API]
    API --> DB[PostgreSQL facts and revisions]
    API --> Rules[Deterministic screening]
    YAML[Version-pinned YAML] --> Rules
    API -. optional development extraction .-> Gemini[Gemini typed proposals]
    Gemini -. confirmation required .-> React
```

## Measured results and limits

- Static and adaptive structured intake each matched **60/60** frozen reference dispositions, including a **visible** 20-case holdout. They asked **668** and **670** questions respectively. An offline categorical-first experiment asked **668**. Independent evaluation is pending. [Evaluation](docs/EVALUATION.md)
- Two six-user, 65-second isolated local k6 runs completed **84/84** sessions each at **7.25–7.32 successful requests/s** with **224–241 ms** successful P95 latency. Public-mode runs kept the standard limiter and returned **55 HTTP 429s in 733 requests** with zero unexpected responses. [Performance and conditions](docs/PERFORMANCE.md)
- Gemini live testing awaits confirmed free-tier configuration. OpenAI and public extraction examples use mocked outputs. API spend was **$0**. Independent evaluation, human policy verification, participant research, manual screen-reader validation and hosted CI remain pending.

## Development and checks

Use the [development setup](docs/PHASE1.md) and [deployment commands](docs/DEPLOYMENT.md) for backend, browser and release tests. Public mode blocks free-text intake and keeps provider policies referral-only. The legacy wizard is local-only. Hosted release is blocked on OS findings and external checks. [Security and privacy](docs/SECURITY.md) · [Release-readiness report](docs/RELEASE_READINESS.md)
