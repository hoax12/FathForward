# PathForward

**Policy-aware utility assistance screening | Deterministic decision engine · Adaptive intake · Transactional PostgreSQL**

PathForward is a full-stack decision-support system that helps reviewers navigate utility assistance rules through a fictional Los Angeles County demo. It separates fact collection from eligibility logic: typed, confirmed facts drive a version-pinned policy engine, while optional LLM extraction can propose facts but cannot decide eligibility.

**Stack:** Python · FastAPI · PostgreSQL · SQLAlchemy · Alembic · YAML · React · TypeScript · Docker · pytest · Playwright · k6

## Engineering at a glance

| Area | Implementation |
|---|---|
| Policy evaluation | Deterministic YAML rules, explicit missing-data handling and version-pinned explanations |
| Adaptive intake | Policy-dependent questioning with confirmation, corrections, skipping and stopping rules |
| Persistence | Transactional session state, fact revisions, ownership controls and schema migrations |
| AI integration | Typed Gemini/OpenAI proposal adapters with mocked error-path coverage; public mode is keyless |
| Evaluation | Frozen synthetic screening cases, comparative questioning experiments, regression tests and repeat local load tests |

| Recorded result | Measurement context |
|---|---|
| **60/60** reference dispositions matched | Synthetic set, including a visible 20-case holdout; both fixed-order and adaptive strategies |
| **10/10** correct abstentions | Non-definitive labels on the same frozen set |
| **174–244 ms** successful-request p95 | Two isolated local six-user k6 runs; 84/84 sessions completed in each |
| **41 backend + 11 browser tests** | Recorded local release-candidate regression results |

These are local, project-reported measurements, not a claim of real-world eligibility accuracy or production capacity. Public-mode load tests showed a latency regression; adaptive questioning did not reduce question burden in the measured comparison. Real providers determine actual eligibility.

## Watch the demo

[Watch the 75-second browser demo](docs/demo/pathforward-demo.webm) · [Narration script](docs/demo/NARRATION.md) · [Reviewer walkthrough](docs/REVIEWER_DEMO.md)

The recording follows Alex through adaptive questions, an income correction, a skipped question, and preliminary results with official referral links and pinned policy versions. It ends with the mock extraction panel. Hosted demo URL pending release approval and deployment. The [local demo](http://127.0.0.1:18082) is available after the quickstart below.

| Desktop screening results | Mobile adaptive question |
|---|---|
| <img src="docs/demo/desktop-results.png" alt="Desktop screening results showing the fictional electricity outcome and expanded policy version" width="640"> | <img src="docs/demo/mobile-adaptive.png" alt="Mobile screening question with confirm and skip controls and the household's provider answers" width="230"> |

[Desktop landing](docs/demo/desktop-landing.png) · [Desktop adaptive question](docs/demo/desktop-adaptive.png) · [Mobile landing](docs/demo/mobile-landing.png) · [Mocked examples](docs/demo/desktop-mocked.png)

## Try the local demo

Create the ignored local database password file with the [PostgreSQL setup](docs/PHASE1.md). With Docker running, start the loopback release from the repository root:

```powershell
docker compose --env-file .env.phase1.local -f compose.yaml -f compose.release.yaml up -d --build --wait
```

Open [the local frontend](http://127.0.0.1:18082). Choose Alex, Jordan, or Sam, confirm or skip fictional answers, and review the screening. Open **Mocked AI extraction examples** to view fixed fictional messages and their labeled mock outputs. Public mode uses structured fictional choices and has no live model calls. [Reviewer walkthrough](docs/REVIEWER_DEMO.md)

## System architecture

The application separates policy decisions, persistence and optional inference. React renders adaptive questions and results. FastAPI protects sessions, validates facts, and runs the version-pinned YAML evaluator. PostgreSQL stores revisions and transactional session state, and Alembic manages the schema. Electricity and gas are separate facts. Model suggestions are optional and require confirmation in the development flow. Real-provider policy activation requires human review.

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

- Fixed-order policy-dependent and adaptive structured intake each matched **60/60** frozen reference dispositions, including a **visible** 20-case holdout. They asked **668** and **670** questions respectively. An offline categorical-first experiment asked **668**. Both strategies share policy dependency, skip and stopping logic. Adaptive asked two more questions and showed no maintenance advantage on the tested policy edits. The ZIP reviewer reproduced these results. The concealed benchmark is pending. [Evaluation](docs/EVALUATION.md)
- Two six-user, 65-second isolated candidate k6 runs completed **84/84** sessions each at **7.26–7.40 successful requests/s**. The standard public limiter returned **66 HTTP 429s in 678 requests**, with zero unexpected responses. Public successful P95 was higher than in the earlier local runs. [Performance and conditions](docs/PERFORMANCE.md)
- Gemini is the intended live extraction provider. Both adapters use direct HTTP through `httpx` and have mocked regression coverage. The environment-based provider factory intentionally leaves the implemented OpenAI adapter disabled. Live Gemini testing and extraction quality evaluation await verified free-tier access. The demo is keyless, public examples are labeled mocked, and API spend was **$0**. The concealed benchmark, human policy review, participant research, manual screen-reader validation and hosted CI remain pending.

## Development and checks

The release candidate passed **41 backend and PostgreSQL tests** and **11 Edge Playwright tests**, including keyboard and automated axe checks. Open **Policy details** on a result card to see the pinned version. Use the [development setup](docs/PHASE1.md) and [deployment commands](docs/DEPLOYMENT.md) for backend, browser and release tests. Public mode blocks free-text intake and keeps provider policies referral-only. The legacy wizard is local-only. The previously scanned release runtime images had zero high or critical Trivy OS-package findings. The full-chain gate and hosted checks remain open. [Security and privacy](docs/SECURITY.md) · [Release-readiness report](docs/RELEASE_READINESS.md)

## Explore the implementation

| Component | Location |
|---|---|
| Policy engine and question selection | [backend/policy/](backend/policy/) |
| Typed extraction adapters | [backend/ai/](backend/ai/) |
| Transactional persistence | [backend/storage/](backend/storage/) |
| Database migrations | [backend/migrations/](backend/migrations/) |
| Backend regression suite | [backend/tests/](backend/tests/) |
| Frozen cases and benchmark artifacts | [benchmark/](benchmark/) |
| Engineering decisions | [docs/DECISIONS.md](docs/DECISIONS.md) |

**Project status:** local technical review candidate. Hosted deployment, concealed evaluation, live extraction quality and human policy review remain pending. See [external validation](docs/EXTERNAL_VALIDATION.md) for the open evidence gates.
