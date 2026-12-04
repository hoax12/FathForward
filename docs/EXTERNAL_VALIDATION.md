# External validation runbook

Current status: no independent packet, account-level Gemini confirmation, human policy sign-offs, or participant observations have been supplied. Keep public screening fictional and real-provider policies referral-only while this work is pending.

## Concealed 24-case benchmark

The [independent evaluation protocol](INDEPENDENT_EVALUATION.md) defines the author, second reviewer and separate custodian roles. The custodian uses a directory outside the checkout and out of developer view. Put the following files in the sealed packet.

- `cases.json` contains an array of 24 fictional cases. Each object has `id`, `as_of` (ISO date), `programs` (program ID to exact version), `answers` (typed facts, with optional unknowns left absent or null), and optional `corrections` (ordered fact patches).
- `labels.json` contains one object per case/program/version with `id`, `program`, `version`, `expected`, `human_verification`, `source_locator`, and `rationale`. Use `referral` for unresolved human-verification cases. Authors derive labels from reviewed documents before evaluating code.
- `policies/` contains the exact reviewed YAML snapshots. `manifest.json` maps `cases.json`, `labels.json` and each relative `policies/<file>.yaml` to a SHA-256 hex digest. Store the manifest digest and tested Git revision separately with the custodian.

From `backend`, in the custodian's private environment:

```powershell
python -B -m policy.concealed_eval --packet C:/private/pathforward-packet --output C:/private/pathforward-packet/aggregate.json
```

The runner verifies hashes, prevents reading a packet from the repository, pins each program version, and writes aggregate counts only. It records decision-level denominators separately from case-level questioning and corrections. No preview is exposed to an application session. The committed regression test exercises the runner with a repackaged slice of the already-visible reference set. That fixture does not count as independent validation.

## Gemini smoke and larger evaluation

In Google AI Studio, verify the actual project is free tier, billing is disabled, the configured model is available and the account's daily and minute allowances cover the slice. Follow the [Gemini terms](https://ai.google.dev/gemini-api/terms), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), and [pricing](https://ai.google.dev/gemini-api/docs/pricing). Store the key outside the checkout. Use the local keyless-by-default server configuration in [Evaluation](EVALUATION.md). Enable the opt-in only after account verification.

```powershell
python -B -m ai.live_smoke
python -B -m ai.live_smoke --live --port 8000 --output C:/private/gemini-smoke.json
```

For the larger evaluation, an independent reviewer freezes a JSON object with `synthetic_only: true` and a `cases` array of 19–500 fictional messages, including corrections, ambiguity and adversarial instructions. Each row follows the repository smoke fixture format. Use the reviewer's checksum and a slice that fits verified remaining limits.

```powershell
python -B -m ai.live_smoke --dataset C:/private/gemini-expanded.json --sha256 REVIEWER_SHA256 --offset 0 --count 10
python -B -m ai.live_smoke --live --dataset C:/private/gemini-expanded.json --sha256 REVIEWER_SHA256 --offset 0 --count 10 --output C:/private/gemini-batch-01.json
```

The first expanded command validates without network calls. For subsequent slices, advance by the observed number of processed messages and reconcile failures before repeating any case. Leave room for retries and allow the quota window to reset before further calls. Use only known fictional intake. Stop on exhaustion or loss of verified tier. Sum counts across disjoint slices and recompute ratios and percentiles from denominators and samples. Keep mocked OpenAI results separate.

## Human policy verification

Assign a human policy owner and a second reader. Open the official sources in [policy research](POLICY_RESEARCH.md) and verify the current program version, eligibility scope and relevant section. For each case, record the checked date, exact document version or archived locator, coverage area, exception wording, any provider confirmation, reviewer names or organizational roles, disposition, and unresolved questions in private notes. Escalate contradictory provider instructions for written clarification.

| Frozen case | Verification action |
|---|---|
| LA-053 | Determine which SCE process applies to a master-meter/submetered tenant and which party can apply. |
| LA-054 | Check the SCE account-holder exception for landlord or property-manager-paid accounts and required proof. |
| LA-055 | Confirm the SoCalGas basis and period for income following recent unemployment. |
| LA-057 | Reconcile the published SCE FERA income thresholds and any categorical route. |
| LA-058 | Verify LADWP EZ-SAVE account holder, service and residence scope. |
| LA-059 | Confirm LIHEAP agency service area, intake and prioritization for the relevant locality. |
| LA-060 | Obtain an effective SCE table covering the screening date after the published table expires. |

Keep unresolved cases referral-only. Policy approval, adding a new sourced version and changing a hosted approval allowlist require a separate authorized review.

## Usability and screen-reader sessions

Schedule 5–8 consenting adults according to the [research protocol](USER_RESEARCH.md). Before each session, start the local release and run `python scripts/check_release.py --port 18082`. Use the [moderator script](research/MODERATOR.md), fictional task sheets, feedback form and anonymized results template. Record test build, browser, viewport, accommodations, elapsed time and observed result comprehension. Counterbalance the order when comparing modes. Use the confirmed keyless build for the core tasks. Skip live extraction unless separate tier and privacy checks pass.

Separately have a reviewer complete keyboard and screen-reader checks with a documented browser and assistive technology. Record the announced labels, focus changes, dynamic outcomes, error messages and recovery after reload. Automated axe results remain a separate evidence stream. No participant or manual assistive-technology results are currently available.

### Exact loopback Gemini smoke commands

Run only with explicit authorization, a confirmed free-tier project with billing disabled, access to `gemini-3.1-flash-lite`, and verified RPM, TPM and daily headroom. Keep retries within the verified quota. Limit the first run to one fictional message and expand in disjoint slices after reviewing the result. Use an operator-only output directory outside Git.

In the first PowerShell session, start the local PostgreSQL service and use its migrated database URL. From the repository root:

```powershell
docker compose --env-file .env.phase1.local up -d --wait db
Set-Location backend
$env:DATABASE_URL = Read-Host -MaskInput 'Local PostgreSQL SQLAlchemy URL'
python -B -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Local migration failed.' }
$env:PATHFORWARD_PUBLIC_DEMO = '0'
$env:PATHFORWARD_APPROVED_POLICY_DIGESTS = ''
$env:LLM_PROVIDER = 'gemini'
$env:GEMINI_MODEL = 'gemini-3.1-flash-lite'
$env:PATHFORWARD_ENABLE_PROVIDER_CALLS = '1'
$env:GEMINI_FREE_TIER_CONFIRMED = '1'
$env:MAX_LLM_CALLS_PER_SESSION = '1'
$env:MAX_LLM_GLOBAL_CALLS_PER_MINUTE = '1'
$env:MAX_LLM_GLOBAL_CALLS_PER_DAY = '1'
$env:GEMINI_API_KEY = Read-Host -MaskInput 'Verified free-tier Gemini API key'
try {
  python -B -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
} finally {
  Remove-Item Env:GEMINI_API_KEY,Env:DATABASE_URL,Env:PATHFORWARD_ENABLE_PROVIDER_CALLS,Env:GEMINI_FREE_TIER_CONFIRMED
}
```

In a second PowerShell session from the repository root, verify the fixture offline first and use the same Gemini configuration and key for the live entry-point guard.

```powershell
Set-Location backend
python -B -m ai.live_smoke
$env:LLM_PROVIDER = 'gemini'
$env:GEMINI_MODEL = 'gemini-3.1-flash-lite'
$env:PATHFORWARD_ENABLE_PROVIDER_CALLS = '1'
$env:GEMINI_FREE_TIER_CONFIRMED = '1'
$env:MAX_LLM_CALLS_PER_SESSION = '1'
$env:MAX_LLM_GLOBAL_CALLS_PER_MINUTE = '1'
$env:MAX_LLM_GLOBAL_CALLS_PER_DAY = '1'
$outputDir = Read-Host 'Existing private output directory outside Git'
if (-not (Test-Path -LiteralPath $outputDir -PathType Container)) { throw 'Output directory is unavailable.' }
try {
  $env:GEMINI_API_KEY = Read-Host -MaskInput 'Same verified free-tier Gemini API key'
  python -B -m ai.live_smoke --live --port 8000 --offset 0 --count 1 --output (Join-Path $outputDir 'gemini-rc1-smoke.json')
} finally {
  Remove-Item Env:GEMINI_API_KEY,Env:PATHFORWARD_ENABLE_PROVIDER_CALLS,Env:GEMINI_FREE_TIER_CONFIRMED
}
```

Stop Uvicorn after the smoke test. Treat refusal, quota exhaustion, invalid schema or unavailable service as observed outcomes. Increase the budget for additional offsets only after rechecking actual free-tier headroom. The current release has zero live Gemini observations. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)
