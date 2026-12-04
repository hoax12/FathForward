# Phase 4 release readiness

Local validation completed on December 3, 2026. The demo is ready for local technical review. Hosting remains blocked by container advisory findings, account checks and release approval.

## Completed implementation

- Keyless fictional screening with typed confirmation, correction, skipping, version-pinned YAML and deterministic explanations. Public mode uses fictional presets, disables free-text intake and leaves real-provider cases referral-only.
- Local Compose release and isolated capacity configurations, Alembic migrations, an optional hosted image audit gate, and deployment and rollback procedures.
- Preserved frozen labels and original raw results. Added repeat load artifacts, raw Trivy reports, an external benchmark harness and a verified-free-tier evaluation procedure. OpenAI and Gemini mocked regression coverage remains in place.

## Verified checks

| Check | Local result |
|---|---|
| Backend and PostgreSQL | 40 passed, including rollback, concurrency, ownership, expiration, purge, cascade deletion and exact policy version pinning |
| Frontend | Production build passed and 11 Edge Playwright tests passed, including responsive keyboard flows and automated axe checks |
| Release verification | Local public API and frontend route probes passed. Alembic reported no schema drift. Tested logs contained none of the fictional marker, ephemeral owner token or database password checked by the probe. |
| Dependency and credential scans | npm audit and pinned pip audit reported zero known findings. pip check passed. Credential pattern scan flagged zero files. |
| Container OS scan | High and critical findings remain in both final images. The optional hosted audit gate is expected to fail until the images are remediated. |

Manual screen-reader checks and hosted CI are pending. See [Security](SECURITY.md) and [Deployment](DEPLOYMENT.md) for scope and reproduction.

## Experimental findings

On the visible frozen dataset, static, adaptive and categorical-first each matched 60/60 reference dispositions. They asked 668, 670 and 668 questions respectively. Adaptive questioning did not outperform static skip logic, and the tested policy edits demonstrated no maintenance advantage for either approach. Categorical-first saved two prompts relative to the original adaptive order in two cases. General superiority and accuracy against independent or real households remain unestablished. [Evaluation](EVALUATION.md)

Two isolated local runs completed 84/84 sessions each at 7.25–7.32 successful requests per second, with successful P95 latency of 223.7–240.9 ms. The standard public-mode runs completed 53/53 and 60/60 created sessions. All 55 observed errors across 733 public requests were HTTP 429 responses. These numbers describe the six-user paced local workload. [Performance, commands and raw results](PERFORMANCE.md)

## External prerequisites and release gates

- The independent 24-case benchmark needs a custodian, externally labeled cases and pinned policy snapshots. Existing visible fixtures exercised only the harness.
- The Gemini smoke and larger evaluation need verified free-tier access, the selected model and the remaining quota. Live results are pending. Public examples remain visibly mocked and API spend was $0.
- Seven policy cases require human review, and the planned 5–8 usability sessions require recruitment and consent. Manual screen-reader validation requires a reviewer with assistive technology. [External validation procedures](EXTERNAL_VALIDATION.md)
- Hosting requires remediation and rescanning of the runtime images, account-level quota and billing checks, separate push and deployment approval, successful hosted CI and post-release edge verification. Keep unapproved policies referral-only throughout.

## Resume-ready evidence

- Built a React, FastAPI and PostgreSQL utility-assistance demo with keyless structured intake, deterministic policy evaluation and version-pinned screening sessions.
- Compared three question-ordering strategies on 60 frozen synthetic cases and published exact outcomes and question burden, including the adaptive strategy's two extra prompts.
- Validated the local release with 40 backend and 11 browser tests, repeated public and isolated k6 runs, and a reproducible Trivy image audit that documented unresolved release blockers.
