# Phase 2 local verification

Use the [local PostgreSQL setup](PHASE1.md) through `alembic upgrade head`. Migration `0002_extraction_quota` upgrades existing sessions with a zero call count. From `backend`, run the regression suite against a migrated disposable database:

```powershell
python -B -m unittest discover -s tests -v
python -B -m policy.question_benchmark
python -B -m policy.benchmark --split held-out
```

Set `TEST_DATABASE_URL` to the local database and keep `DATABASE_URL` unset for the backend test process. The Playwright configuration forwards the test URL to its own FastAPI instance and disables live provider calls. From `frontend`, run `npm ci`, `npm run build`, and `npm run test:smoke`. Use the Playwright Chromium install or set `PLAYWRIGHT_CHANNEL=msedge` for installed Edge.

## 2A adaptive selection

`GET /api/v1/sessions/{id}/next-question` returns the selected fact, its prompt, related YAML rule paths and a reason. The owner may request `strategy=static` for fixed ordering with the same skip logic. Both use the same pruned dependency walk. The adaptive ranking prioritizes affected programs, then sensitivity and burden. Relevance uses structural three-valued evaluation. It does not solve global satisfiability across contradictory or redundant predicates. The comparison uses known fixture answers or records a skip when the fixture lacks one.

## 2B structured conversation

With `DATABASE_URL` set, the root browser route starts the PostgreSQL-backed conversation. Three named fictional household starters prefill selected structured facts. Fresh sessions pin official referral entries and separately labeled fictional examples. Browser session storage holds only the session ID and owner token for same-tab reload. Confirmed facts, skips, correction history, expiration and deletion use the owner-protected database API. Corrections clear the previous result display and trigger a new screening when requested. The earlier Phase 0 flow remains available at `/legacy` and as the fallback in installations without PostgreSQL. Its in-memory result IDs remain usable through their original route until they expire.

## 2C extraction boundary

Default mode is `none`. Only after explicit approval for paid calls, set `PATHFORWARD_ENABLE_PROVIDER_CALLS=1`, `PATHFORWARD_EXTRACTION_PROVIDER=openai` or `gemini`, and the corresponding server-side model and key variables. The model variables are `OPENAI_EXTRACTION_MODEL` and `GEMINI_EXTRACTION_MODEL`. The key variables are `OPENAI_API_KEY` and `GEMINI_API_KEY`. Missing or invalid configuration leaves structured intake available. Keep keys out of frontend configuration and version control.

The adapters use the published [OpenAI Structured Outputs API](https://developers.openai.com/api/docs/guides/structured-outputs) and [Gemini generateContent API](https://ai.google.dev/api/generate-content). They can propose only county, electricity provider, gas provider, primary-residence status, household size, and gross annual income. Confirmation uses the structured fact endpoint and optimistic revision checks. Extraction cannot write facts or make screening decisions. The API suppresses proposals for confirmed facts and checks session ownership and revision before calls and before returning suggestions.

Each request allows at most two upstream attempts with a five-second timeout per attempt. The session reserves at most three upstream calls, including retries and failures. The reservation transaction ends before the network call. The application stores quota counts and confirmed structured facts. It keeps raw text and unconfirmed proposals out of persistence and telemetry. The optional browser control explains the external transfer before submission. Provider-side data handling is outside this application. No live provider calls or provider quality comparisons were run.
