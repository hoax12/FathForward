# Phase 1 local development

The existing browser wizard remains a synthetic demonstration. Phase 1 adds a separate, keyless, developer-facing API for synthetic household screening. It is mounted only when `DATABASE_URL` is set. Use a dedicated disposable development database and fictional facts.

From the repository root in PowerShell with Docker Desktop running:

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements-phase1.txt
if (-not (Test-Path -LiteralPath .env.phase1.local)) {
    ('PATHFORWARD_DB_PASSWORD=' + [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))) | Set-Content -LiteralPath .env.phase1.local
}
docker compose --env-file .env.phase1.local up -d --wait db
$dbPassword = (Get-Content -LiteralPath .env.phase1.local -Raw).Trim().Split('=', 2)[1]
$env:TEST_DATABASE_URL = "postgresql+psycopg://pathforward:${dbPassword}@127.0.0.1:55432/pathforward"
Set-Location backend
$env:DATABASE_URL = $env:TEST_DATABASE_URL
& ../.venv/Scripts/python.exe -B -m alembic upgrade head
& ../.venv/Scripts/python.exe -B -m alembic check
Remove-Item Env:DATABASE_URL
& ../.venv/Scripts/python.exe -B -m unittest discover -s tests -v
& ../.venv/Scripts/python.exe -B -m policy.benchmark --split development
```

To start the Phase 1 API from `backend`, set `$env:DATABASE_URL = $env:TEST_DATABASE_URL` and run `& ../.venv/Scripts/python.exe -B -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log`. Keep `PATHFORWARD_APPROVED_POLICY_DIGESTS` unset for routine local testing. Both CARE policies will refer until a human reviewer checks the source gaps and an authorized operator supplies the reviewed policy digest. The repository ships no approved digest. Draft preview is available only through offline code such as the benchmark command. Shutdown the local database with `docker compose --env-file .env.phase1.local stop db` from the root. The ignored local password file is required to restart the same volume.

| Request under `/api/v1/sessions` | Contract |
| --- | --- |
| `POST /` (omit trailing slash) | Create a session with `{"synthetic":true}`. Returns a server-generated ID and owner token. |
| `GET /{id}` | Read the current revision, confirmed facts, expiration, and policy pins. |
| `PATCH /{id}/facts` | Supply `expected_revision` and `facts`. Explicit null clears a fact. A successful batch increments the revision once. |
| `POST /{id}/questions` | Supply `expected_revision`, a fact name, and event `shown`, `answered`, or `skipped`. |
| `POST /{id}/screen` | Supply `expected_revision`. Records the chosen policy versions, results and explanations for that revision. |
| `DELETE /{id}` | Delete the session and its private records. |

The owner sends the opaque token as `Authorization: Bearer <owner-token>` on all session-scoped calls. Writes to facts, questions and screening require a UUID `Idempotency-Key`. The same key and payload replay the original response; a changed request or stale revision receives HTTP 409. Session creation always allocates a new session. Reads and deletes of expired or unauthorized sessions receive 404. Screening uses the current Los Angeles civil date and the session's exact pinned versions.

See [policy evidence](POLICY_RESEARCH.md) and [benchmark protocol](../benchmark/phase1-v1/README.md).
