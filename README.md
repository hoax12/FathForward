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

Phase 0 screening does not call a model. Legacy Gemini experiment modules are separate from the application entry point. Their optional dependencies are in `backend/requirements-gemini.txt` and model selection uses `GEMINI_MODEL`. Future work will evaluate OpenAI Structured Outputs as the primary conversational extractor and Gemini as a comparison provider.

## Phase 1 foundation

The optional [local PostgreSQL setup](docs/PHASE1.md) adds a keyless structured API, policy version pinning, and a restricted deterministic evaluator. [Provider evidence](docs/POLICY_RESEARCH.md) documents the policy drafts and referral-only programs. The browser wizard continues to use the Phase 0 synthetic flow.
