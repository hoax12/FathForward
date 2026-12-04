# PathForward

PathForward is a local screening demo for Los Angeles County. It uses 15 synthetic program examples and fictional intake profiles. Example criteria, documents, amounts, and timelines illustrate the screening workflow. For real assistance, contact your utility provider or a local referral service.

The React wizard collects structured facts. FastAPI screens the synthetic examples against mandatory criteria and ranks the remaining examples. A missing mandatory fact prevents a match. The county is selected by the user, and screening runs locally with no model provider.

## Local setup

Use Python 3.12 and Node 22. From the repository root:

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Set-Location backend
& ../.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log
```

From `frontend` in another shell:

```powershell
npm.cmd ci
npm.cmd run dev
```

Open the Vite URL and load one of the fictional profiles or enter fictional details. The Vite proxy forwards requests to FastAPI. Use one backend worker for the in-memory demo. A result belongs to the browser session that submitted it and expires after 15 minutes. The results page also offers immediate deletion.

## Tests

Install `backend/requirements-test.txt` into the virtual environment. With that environment active, run the backend suite from `backend`:

```powershell
python -m unittest discover -s tests -p test_phase_zero.py -v
```

From `frontend`:

```powershell
npm.cmd ci
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd run test:smoke
```

Playwright starts its own servers on ports 15173 and 18080. Set `PLAYWRIGHT_CHANNEL=msedge` in the shell to use an installed Edge browser. CI runs the backend tests, frontend build and Chromium smoke tests. See [baseline](docs/BASELINE.md) for the audit findings and repair verification, and [decisions](docs/DECISIONS.md) for Phase 0 implementation choices.

## Provider experiments

Screening is deterministic and keyless. The optional Phase 2 adapters use OpenAI Structured Outputs and Gemini to propose allowlisted facts for explicit confirmation. Provider calls are disabled by default. See [Phase 2 configuration](docs/PHASE2.md) for environment variables and the approval boundary.

## Phase 1 foundation

The optional [local PostgreSQL setup](docs/PHASE1.md) adds a keyless structured API, policy version pinning, and a restricted deterministic evaluator. [Provider evidence](docs/POLICY_RESEARCH.md) documents the policy drafts and referral-only programs.

## Phase 2 conversation

With PostgreSQL configured, the browser starts the adaptive conversation. It offers three fictional households, separate utility providers, structured corrections, and preliminary results with explanations and sources. The original fixture wizard is deprecated at `/legacy` and remains the fallback for installations without PostgreSQL. See [verification and commands](docs/PHASE2.md).

## Phase 3 release preparation

The containerized public portfolio demo uses only the three fictional presets and keeps model calls and real policy approvals disabled. See [local release setup and hosting assessment](docs/DEPLOYMENT.md), [security and accessibility checks](docs/SECURITY.md), [evaluation evidence](docs/EVALUATION.md), and the [usability study materials](docs/USER_RESEARCH.md). Hosted deployment and live provider testing are pending.
