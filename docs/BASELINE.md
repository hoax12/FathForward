# PathForward 2.1 Phase 0 baseline

Audit date 2026-12-03. Upstream `https://github.com/hoax12/PathForward.git`, `master` at `bad92879fbb99013691efcff61f3f0bb6b0eb167`. The supplied parent directory is a source snapshot without Git metadata. The first sandboxed clone failed on GitHub DNS. The approved retry created a clean clone. `git status --short --branch` initially reported only `## master...origin/master`. Comparing each tracked file with the supplied snapshot, normalizing CRLF to LF, found no differences. The supplied [AGENTS.md](../../AGENTS.md) and [master plan](../../docs/MASTER_PLAN.md) were read in full. Both are absent upstream. The supplied plan contains amendments and experiments, with the five defect categories coming from the audit request.

## Current architecture

[App.tsx](../frontend/src/App.tsx) routes to the three-step [intake wizard](../frontend/src/pages/IntakePage.tsx) and [results page](../frontend/src/pages/ResultsPage.tsx). Intake posts a structured profile and free text via the [fetch wrapper](../frontend/src/lib/api.ts). The results page polls a session URL. Vite proxies API calls locally, and the client supports a separate API origin through `VITE_API_BASE`.

[FastAPI](../backend/main.py) reads individual program JSON into memory at startup. POST stores a processing record in a process-local dictionary and schedules a background task. Gemini first [classifies](../backend/ai/classifier.py) the profile and then [extracts](../backend/ai/extractor.py) attributes from free text. Extraction merges into the profile before [traversal](../backend/graph/traversal.py) scores every program. The [ranker](../backend/ai/ranker.py) combines eligibility, speed, capped amount, document count and intent keyword alignment. The [explainer](../backend/ai/explainer.py) takes the top three matches and classified intent. Its failure or empty output triggers a deterministic action plan. This fallback is reached only after classification and extraction succeed.

## Data and notebooks

- All 15 [seed records](../backend/data/programs/) use `example.org` for both source and application URLs. One seed explicitly targets utility arrears or shutoff risk. The fixtures provide no basis for asserting real program eligibility, awards, timing, or application destinations.
- [Ingestion](../backend/notebooks/01_data_ingestion.ipynb) builds hardcoded seeds and assigns `datetime.now().isoformat()` during export. [Graph builder](../backend/notebooks/02_graph_builder.ipynb) reads the same JSON and uses NetworkX to export a snapshot with 88 nodes and 101 edges. [Embedding index notebook](../backend/notebooks/03_embedding_index.ipynb) visualizes that snapshot using NetworkX and Matplotlib. The checked-in embedding index has 15 entries and the NumPy array is 23,168 bytes. Neither embedding artifact nor the graph snapshot participates in live requests.
- [Evaluation notebook](../backend/notebooks/04_evaluation.ipynb) is zero bytes and fails JSON parsing. No benchmark run, frozen labels, accuracy, latency, or user-study measurements were established. Notebook inspection was read-only.

## Mandatory defect reproduction

| Defect | Evidence and observation |
| --- | --- |
| Mandatory eligibility | **API with AI stubs.** An Orange County synthetic profile returned all 15 matches. The utility seed had score 0.6 and `crit_la_county_resident` missing, yet was the first fallback application recommendation. Omitted county gave the same score and recommendation with no scope flag. [Traversal](../backend/graph/traversal.py) weights mandatory criteria and never invokes its mandatory-check helper. |
| Vocabulary | **Executed evaluator.** Wizard values `cash flow`, `rent` and `legal` failed the respective seed tokens `cashflow`, `housing` and `licensing`. `utilities` matched as a positive control. The apparent legal/licensing mapping needs product confirmation because those needs can differ. See [wizard options](../frontend/src/pages/IntakePage.tsx#L26) and [criteria evaluation](../backend/graph/traversal.py). |
| Hardcoded county | **Executed frontend submit handler with a captured request.** Entering synthetic Irvine/92612 produced `{"zip_code":"92612","city":"Irvine","county":"Los Angeles"}`. With those city/ZIP values and the emitted county, the stubbed API raised the utility score to 1.0 and omitted the scope flag. See [payload construction](../frontend/src/pages/IntakePage.tsx#L111). |
| Misleading verification | **API with AI stubs and executed React render.** The API returned `2026-04-17T19:08:42.491004` and omitted `source_url`. Rendering [ProgramCard](../frontend/src/components/Results/ProgramCard.tsx#L148) printed that timestamp after “Verified” and included the seed's placeholder application URL. Notebook inspection traces the field to export time. |
| Keyless execution | **Unstubbed in-process API.** After adding missing dependencies to the audit environment, health reported 15 programs, POST returned HTTP 200 with `processing`, and results returned HTTP 500 with the Gemini SDK's missing-key error. The [client](../backend/ai/client.py) is called unconditionally by classification. No provider request or credentials were needed for this failure. |

## Additional static findings

- [Session routes](../backend/main.py) accept caller-selected session IDs and serve results by ID without an ownership check. Session state can be overwritten, persists without a retention bound during process lifetime, disappears on restart, and cannot be reliably shared by multiple workers. There is no deletion endpoint. The audit did not attempt to access another person's data.
- The [classifier payload](../backend/ai/classifier.py) sends location, income, employment, revenue and free text to Gemini. Extraction sends free text again. The extractor's arbitrary string key/value pairs can affect criteria without user confirmation. Explainer output shape is validated, but program references and factual claims are not checked in code. Raw exception messages can reach clients, and explainer exceptions can be logged. CORS allows wildcard origins with credentials enabled.
- The [schemas](../backend/schemas.py) and [traversal](../backend/graph/traversal.py) collapse missing and failing evidence into the same outcome. Zero criteria gives a perfect score. Data lacks policy versions, trustworthy provenance, verified effective dates, and separate electricity and gas provider facts. The frontend silently defaults income and employment and provides no household-size or provider input.
- [Startup](../backend/main.py) depends on the process working directory, can skip malformed records while health still reports `status: ok`, and imports the ranker twice. Tracked bytecode and Vite cache files add noise. Dependency manifests contain no test command or notebook environment. The Vite proxy targets `localhost:8000`; [Vercel configuration](../frontend/vercel.json) supplies SPA routing only. Production API wiring was not exercised.

## Documentation accuracy

[README](../README.md) correctly describes the broad stack, intake and ranking pipeline, document lists and action-plan feature. “Ranked eligible programs” overstates the evaluator. The ranking weights cover speed, amount, documentation, and intent relevance. Urgency level is used in fallback action guidance but is absent from the ranker's formula. The 90-second claim has no measurement in this baseline. LA County is a demo label and advisory flag rather than an enforced scope boundary. The structured-data privacy claim conflicts with the Gemini payload, and the local setup omits runtime imports and the provider-key requirement for a successful unmodified intake.

[claude.md](../claude.md) lists files absent from the clone, including the environment template, build script, backend tests and several graph modules. The actual notebook directory is under `backend`. Snapshot loading and a local model fallback are absent from the runtime, while the frontend wizard, results and action plan are implemented. Classification, extraction and explanation are three separate provider calls on the full successful path.

## Commands and reproducibility

Windows PowerShell, Python 3.12.3, Node 22.18.0 and npm 10.5.0. Run below from the clone root. The Python versions observed after installing the unpinned manifest were FastAPI 0.165.1, Pydantic 2.14.4, Uvicorn 0.55.0 and google-generativeai 0.8.6. Existing host Python also failed with a mixed-environment cryptography import error, so the isolated environment is the reference.

```powershell
git clone https://github.com/hoax12/PathForward.git PathForward
Set-Location PathForward
git status --short --branch
git rev-parse HEAD
git ls-files
python -m venv .baseline-venv
& ./.baseline-venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Set-Location backend
& ../.baseline-venv/Scripts/python.exe -B -c 'import main'
# Expected ImportError on google.genai. Add the missing imports locally for the audit.
& ../.baseline-venv/Scripts/python.exe -m pip install google-genai==1.72.0 python-dotenv==1.0.1
Remove-Item Env:GEMINI_API_KEY,Env:GOOGLE_API_KEY,Env:GOOGLE_GENAI_USE_VERTEXAI,Env:GOOGLE_CLOUD_PROJECT,Env:GOOGLE_CLOUD_LOCATION -ErrorAction SilentlyContinue
& ../.baseline-venv/Scripts/python.exe -B -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Use a fresh clone without a dotenv file for the keyless test. Uvicorn completed startup after the local dependency workaround. Loopback HTTP from the command sandbox timed out, so the API observations use FastAPI's in-process test client. From `backend`, run this PowerShell probe in the same keyless environment.

```powershell
@'
from fastapi.testclient import TestClient
import main
from schemas import ClassifiedIntent, IntakeProfile
from graph.traversal import evaluate_criterion

body = dict(location=dict(county='Orange', city='Irvine', zip_code='92612'),
            income_band='20-35k', employment_status='employee',
            urgent_needs=['cash flow','rent','legal','utilities'], free_text='Synthetic audit profile')
with TestClient(main.app) as c:
    print('health',c.get('/health').json())
    r=c.post('/api/intake',json=body)
    print('intake',r.status_code,r.json()['status'])
    r=c.get('/api/results/'+r.json()['session_id'])
    print('keyless',r.status_code,r.json())
p = IntakeProfile(**body)
print('vocabulary',[(v,evaluate_criterion(p,'urgent_needs','contains',v))
                    for v in ('cashflow','housing','licensing','utilities')])
main.classify_intent = lambda p: ClassifiedIntent(primary_intent='utilities', urgency_level='this_week', confidence=1)
main.extract_attributes = lambda text: {}
main.generate_action_plan = lambda intent, matches: []
with TestClient(main.app) as c:
    for county in ('Orange','Los Angeles',None):
        r = c.post('/api/intake',json=dict(body,location=dict(body['location'],county=county)))
        j = c.get('/api/results/'+r.json()['session_id']).json()
        m = next(x for x in j['ranked_matches'] if x['program_id']=='prog_211la_utilities_001')
        print('stubbed',county,len(j['ranked_matches']),j['fairness_flags'],m['eligibility_score'],
              m['eligibility_criteria_missing'],m['data_verified_date'],'source_url' in m,
              j['action_plan'][0].get('program_id'))
'@ | & ../.baseline-venv/Scripts/python.exe -B -
```

In a separate shell from `frontend`:

```powershell
npm.cmd ci --fetch-retries=0
npm.cmd ls --depth=0
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --strictPort
```

The sandboxed npm install hit registry DNS and left an incomplete tree after overlapping an approved retry. A subsequent clean approved install added 140 packages and reported 11 advisories (1 low, 4 moderate, 6 high). This is the install-time report, without any exploitability review. TypeScript 5.9.3 and Vite 6.4.2 built successfully, with React 18.3.1 and React Router 6.30.3 from the lockfile. The build warned about outdated Browserslist data. Vite reported ready. The UI evidence used the actual handler transpiled with TypeScript and invoked in Node with an intercepted `submitIntake`. The card was loaded through Vite SSR and rendered with React. Browser end-to-end navigation and live Gemini success remain unverified.

## Proposed Phase 0 follow-through for review

| Task | Acceptance criteria |
| --- | --- |
| Make local setup repeatable | Declare the SDK and dotenv dependencies used at import, pin an agreed Python dependency set, and document working directories plus clean install commands. A fresh checkout can reach health and build the frontend using documented commands. |
| Preserve the baseline as regression coverage | Convert the five probes into repeatable checks with synthetic fixtures and fixed AI responses for post-classification paths. Verify both controls and failures, record which checks exercise the real keyless flow, and keep seed data unchanged. |
| Document prototype limits | Correct setup and README/Claude claims about eligibility, privacy, demo geography, provenance and performance. The docs clearly identify fixture links, service dependencies and unmeasured claims. |
| Record the review gate | Triage session ownership and data handling, misleading scope and verification, and dependency advisories. Record required regression tests and agree on the next phase before changing screening or deploying. Freeze benchmark labels before implementing a replacement engine. |

Audit scope ends here. Source code, policy data and benchmark labels were left untouched.

## Phase 0 repair verification

The audit above describes upstream commit `bad9287` before repair. Its probes reproduce that checkout's behavior. The regression suites below cover the repaired working tree.

| Check | Observed repair result |
| --- | --- |
| Mandatory criteria | Missing and false mandatory facts both prevented matches and downstream guidance. The evaluator preserves unknown separately from false. |
| Vocabulary | Legacy cash-flow and rent values normalize to the seed vocabulary. The wizard submits canonical values and offers business licensing independently of legal needs. |
| County | Browser submission preserved the explicitly selected outside-county value for Irvine/92612 and showed no matches. API tests also covered missing county and normalized Los Angeles County. County is self-reported. |
| Synthetic metadata | Results showed synthetic labeling and contained no agency attribution, verification date, or apply links. A comparison with Git HEAD confirmed metadata-only edits across all 15 seeds. The offline graph now has 76 nodes and 86 edges after removing agency nodes and edges. |
| Keyless screening | API and browser tests passed in a fresh virtual environment with neither provider SDK installed. The browser run explicitly cleared the provider key variables. |
| Data handling | Tests covered server-issued IDs, forbidden reads and deletions without ownership, expiry, bounded storage, deletion, disabled API caching and sanitized errors. Browser checks confirmed same-tab reload, separate-context denial and deletion. The server retains only computed results and keeps session access in memory for a single worker. |

Commands and results on Windows with the same Python and Node major versions as the audit:

- `python -m venv .venv` and `python -m pip install -r backend/requirements-test.txt` through the fresh virtual environment installed the declared dependencies. `python -m pip check` reported no broken requirements.
- `python -B -m unittest discover -s tests -v` from `backend` passed all 9 tests. Starlette emitted a test-client deprecation warning for the current HTTPX adapter.
- `npm.cmd run build` from `frontend` passed with an outdated Browserslist data warning.
- `npm.cmd run test:smoke` with `PLAYWRIGHT_CHANNEL=msedge` passed both end-to-end tests using real Python and Vite servers. The first sandboxed attempt could not launch Edge. The successful run used an approved headless launch and dedicated test ports.
- Executed the first three notebooks' code cells from a temporary copy of the synthetic inputs. Seed inspection loaded 15 records, graph generation produced 76 nodes and 86 edges, and rendering completed with the expected non-interactive Matplotlib warning. The empty evaluation notebook and embedding data were left as historical artifacts.
- `git diff --check` passed. The Playwright installation reported the same 11 npm advisories as the audit. No advisory remediation or exploitability analysis was part of this change.

The [CI workflow](../.github/workflows/ci.yml) runs the backend tests, production build and browser smoke tests on push and pull request. The GitHub-hosted workflow has not run for this local change. The repair used no paid provider calls and deployed no services. Future provider selection is recorded in [engineering decisions](DECISIONS.md).

## Phase 0 provisional review

The reviewed repairs are in local commit `972385a`. The npm audit reported 11 affected dependency entries before `npm audit fix` and 2 afterward. Both remaining entries trace to React Router 6. The suggested remediation crosses a major version. Existing navigation uses fixed internal targets and the app has no server-rendered hydration, but route matching remains reachable in the browser. Treat the remaining advisories as a release-review item. The added-text credential scan found no matches, and generated files were either removed or ignored. Re-ran all 9 Phase 0 backend tests, the frontend build and both browser tests.

## Phase 1 reproducible verification

See [policy evidence](POLICY_RESEARCH.md), [benchmark protocol](../benchmark/phase1-v1/README.md) and [local database setup](PHASE1.md).

| Check | Observed result |
| --- | --- |
| `docker compose --env-file .env.phase1.local up -d --wait db` | Started loopback PostgreSQL 17 after starting the local Docker engine. |
| `python -B -m alembic upgrade head` and `python -B -m alembic check` | Applied revision `0001_phase1`. Alembic reported no new upgrade operations. |
| `python -B -m unittest discover -s tests -v` with a dedicated `TEST_DATABASE_URL` | 20 passed, including 9 Phase 0 regressions, 7 policy tests and 4 PostgreSQL integration tests. The rollback injection produced the expected sanitized server error. |
| `python -B -m policy.benchmark --split development` | 40/40 agreement with frozen synthetic dispositions. |
| `python -B -m policy.benchmark --split held-out` | 20/20 agreement with frozen synthetic dispositions. The 60 cases include seven tagged for human verification. |
| `python -m pip check`, `npm.cmd run build`, `npm.cmd run test:smoke` | No broken Python requirements, production build passed, and two Edge tests passed. |
| Mounted FastAPI smoke probe with `DATABASE_URL` | The app served the Phase 0 health endpoint and completed Phase 1 creation, access checks, fact update, referral screening, and deletion without provider credentials. |

These results measure agreement with source-derived synthetic labels. They provide no evidence of real-world eligibility accuracy, population coverage, enrollment outcomes or user performance. The held-out split is reserved but visible in the repository. A human has yet to review the drafts for activation. The API has no provider calls, ZIP-to-provider inference, or public policy approval mechanism. The FastAPI backend continues to serve the Phase 0 browser wizard, and the Phase 1 API is available separately for local synthetic use. Hosted CI remains unverified.

## Phase 2A question-selection verification

Ran `python -B -m policy.question_benchmark` from `backend` over the 40 development scenarios. The fixed-order policy-dependent baseline, with shared dependency and skip logic, asked 459 questions (11.475 per scenario, 3 skipped). The adaptive strategy asked 461 (11.525 per scenario, 5 skipped). Both reproduced all 40 frozen dispositions. This comparison counted simulated prompts across the catalog using supplied or missing fixture answers. It measured neither actual users nor elapsed completion time. The adaptive ordering did not reduce question count in this benchmark. Unit tests exercised YAML threshold edits, a conditional requirement and an overlapping synthetic program without selector changes.

## Phase 2B and 2C verification

With the existing local PostgreSQL volume, `python -B -m alembic upgrade head` applied `0002_extraction_quota` and `python -B -m alembic check` reported no model drift. With `TEST_DATABASE_URL` set, `python -B -m unittest discover -s tests -v` passed 30 tests. `python -B -m policy.benchmark --split held-out` still matched 20/20 dispositions. `pip check` reported no broken requirements.

The Vite production build and all six `npm run test:smoke` tests passed using headless Edge. The browser suite covered two legacy flows and four conversation checks, including a mocked extraction response that did not change a fact until confirmation. Earlier failures included a SQLAlchemy skip lookup error and test locators that assumed a different adaptive order or matched multiple elements. The final run passed after correction. No live provider endpoints were called. The full command sequence and known limitations are in [Phase 2 local verification](PHASE2.md).

## Phase 3 observed checks

| Check | Observation |
| --- | --- |
| `python -B -m unittest discover -s tests` with local `TEST_DATABASE_URL` | 34 passed. The intentionally injected rollback failure generated only the expected sanitized log entry. |
| `python -B -m policy.benchmark --split held-out` | 20/20 frozen visible-holdout dispositions remained unchanged. |
| `npm run build` and `npm run test:smoke` | Build passed. 11 Edge tests passed with the real local release URL, including axe, keyboard and public-mode probes. |
| `alembic upgrade head`, `alembic downgrade 0002_extraction_quota`, `alembic upgrade head`, `alembic check` | Fresh temporary database passed upgrade, rollback, reapplication and schema comparison. An initial test-harness URL replacement changed the username and failed authentication before any migration. The corrected run selected the disposable database without changing the login. |
| Compose release build, `scripts/check_release.py` on ports 18081 and 18082 | Both pinned Docker targets built and passed fictional screening, readiness, owner access, restricted input and deletion checks with local containerized PostgreSQL. |
| `npm audit --json`, `pip-audit --no-deps --disable-pip -r backend/requirements-constraints.txt`, `pip check`, `scripts/scan_credentials.py` | No known dependency advisories in the scanned lock sets, no broken installed dependencies, and zero credential-pattern file matches. |
| `python -B -m ai.live_smoke` and `python -B -m ai.live_smoke --live` | 18 fixture messages validated. Live run blocked by free-tier configuration. Zero upstream requests and $0 API expenditure. |

[Phase 2 review](PHASE2_REVIEW.md) reports per-scenario burden and the retrospective sensitivity check. [Deployment](DEPLOYMENT.md) records the verified documentation and local commands. [Evaluation](EVALUATION.md) specifies metrics for a future authorized Gemini run. The user study has no observations to report.
