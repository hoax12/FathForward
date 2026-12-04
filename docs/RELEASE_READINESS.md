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

On the visible frozen dataset, fixed-order policy-dependent, adaptive and categorical-first each matched 60/60 reference dispositions. They asked 668, 670 and 668 questions respectively. Fixed-order and adaptive prompting share the policy dependency machinery. Adaptive questioning did not outperform fixed-order policy-dependent questioning, and the tested policy edits demonstrated no maintenance advantage for either approach. Categorical-first saved two prompts relative to the original adaptive order in two cases. General superiority and accuracy against independent or real households remain unestablished. [Evaluation](EVALUATION.md)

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

## Feature-freeze release candidate

The candidate is ready for independent local review. Hosting remains gated on the full image-chain decision, hosted checks and approvals.

### Security and regression evidence

| Check | Candidate result |
|---|---|
| Final backend OS scan | 2 critical and 92 high to 0 critical and 0 high |
| Final frontend OS scan | 5 critical and 28 high to 0 critical and 0 high |
| Full image-chain scan | Exit 1. Node build-only zlib and local PostgreSQL libxml2 critical findings remain. Unpatched ancestors also retain findings. |
| Backend and PostgreSQL | 40 passed, matching the baseline |
| Edge Playwright | 11 passed, matching the baseline. Axe and keyboard checks passed at the tested viewport sizes. |
| Build and data | Production frontend build, fresh capacity-stack migration, and Alembic schema comparison passed. |
| Privacy and dependencies | Both public keyless screening and deletion probes passed. Scoped log checks, npm audit, pinned pip audit, pip check and credential pattern scan passed. |

The scan review lists each high or critical runtime advisory, package, installed and fixed versions, exposure assessment and action. Final-image results are scoped to OS packages and the scanned image IDs. The local database finding has no scanner-listed fix. The planned managed database needs its own patch review. [Security](SECURITY.md)

### Provider and external review

Both extraction adapters are implemented and mock-tested and use direct HTTP through `httpx`. The environment-based provider factory intentionally leaves OpenAI disabled and permits only explicitly configured free-tier Gemini or keyless mode. The smoke command validated all 18 fictional fixtures offline. With provider calls disabled, its live entry point exited 2 with zero upstream attempts. Credentials and free-tier confirmation were absent. Live Gemini and OpenAI results and extraction quality evaluation are pending. Public mode is keyless, with mocked examples labeled and free text disabled. API and infrastructure expenditure was $0.

Seven cases still need human policy review. The independent 24-case concealed evaluation, 5–8 usability sessions and manual screen-reader checks await external participants. The 60-case visible benchmark and original raw outputs are unchanged. [External validation](EXTERNAL_VALIDATION.md)

The Render and Neon plan documentation and local equivalents were reviewed. Account quotas, hosted CI, host TLS and logging, rate behavior at the edge and authorization remain release gates. [Deployment](DEPLOYMENT.md)

### Source handoff

The release ZIP is built from the local remediation commit. From the repository root, use the following commands to reproduce it and independently validate its contents.

```powershell
git -c core.autocrlf=false archive --format=zip --output ../PathForward_2.1_Release_Candidate.zip HEAD
python -B scripts/scan_credentials.py --zip ../PathForward_2.1_Release_Candidate.zip
```

The archive includes the source, tests, policies, migrations, benchmark inputs and reports, and complete project documentation. The credential template specifies empty secret values. Git history, ignored local files and build output, the historical PNG, and a generated legacy embedding binary are excluded.

### Resume evidence

- Remediated 127 high or critical OS-package advisory rows across two runtime images and verified the rebuilt artifact IDs with reproducible Trivy reports.
- Revalidated 40 backend and PostgreSQL tests and 11 browser tests, including automated accessibility and public privacy controls.
- Published three question-order comparisons across 60 frozen synthetic cases and reported the absence of an adaptive burden or maintenance advantage.

### Candidate performance

Two isolated runs completed 84/84 sessions each at 7.26–7.40 successful requests/s. Public mode showed a local latency regression, with P95 rising from 222.4–341.1 ms in the earlier runs to 366.2–444.3 ms. All 66 public errors were HTTP 429 responses across 678 requests. All created sessions completed, and neither mode returned an unexpected response. The repeated workload does not isolate the cause. [Performance](PERFORMANCE.md)

### Independent review corrections

The ZIP reviewer reproduced the three visible-set comparisons and reported 26 available backend tests. The local PostgreSQL run includes a separate restart regression. It reproduced the idle sweep defect before the fix and verified physical deletion of the expired session and dependent rows after the fix. Result cards now expose the pinned policy version through keyboard-operable details. The image scan evidence above refers to the original tested image IDs. The full-chain gate and hosted reverse-proxy checks remain release requirements.

## v2.1.0-rc.1 release handoff

The local release candidate is a keyless fictional utility-screening demo with deterministic policy evaluation, accessible policy-version disclosures and PostgreSQL retention that continues on an idle API. The latest complete local suite on the approved application correction `dd70b90` passed **41 backend and PostgreSQL tests and 11 Edge Playwright tests**. The browser suite included keyboard and axe checks at three viewport sizes. The release handoff also independently confirmed both provider credentials were absent inside the API container. Public screening, readiness, guards and deletion passed directly on port 18081 and through the frontend proxy on port 18082.

The release tag identifies the source and runbooks. Hosted CI, approval to publish and deploy, account quota checks, edge checks and the full image-chain gate remain open. The earlier final OS scans reported zero high or critical findings on their scanned runtime image IDs. The build-only Node zlib finding `CVE-2023-45853`, local PostgreSQL libxml2 finding `CVE-2026-6653` and other ancestor findings remain visible. Gemini is still mock-tested and has zero live observations. API and infrastructure spend for this handoff was $0. [Deployment and hosted CI](DEPLOYMENT.md#publish-and-verify-the-tagged-release) · [Security](SECURITY.md#release-candidate-rescan) · [Gemini smoke](EXTERNAL_VALIDATION.md#exact-loopback-gemini-smoke-commands)

### Reproduce the final source archive

```powershell
git -c core.autocrlf=false archive --format=zip --output ../PathForward_2.1.0-rc.1_Source.zip v2.1.0-rc.1
python -B scripts/scan_credentials.py --zip ../PathForward_2.1.0-rc.1_Source.zip
```

### Resume-ready accomplishments

- Built a keyless React, FastAPI and PostgreSQL screening demo with version-pinned deterministic policy evaluation, owner-only sessions, background retention and accessible result disclosures.
- Verified the release with 41 backend tests and 11 browser tests, including keyboard and axe coverage and direct and proxied keyless public checks.
- Evaluated three questioning strategies on 60 frozen synthetic cases and published the absence of a measurable adaptive burden or maintenance advantage in the tested scenarios.
- Remediated 127 high or critical OS-package advisory rows across two scanned runtime images and published unresolved build and local database risks as release gates.
