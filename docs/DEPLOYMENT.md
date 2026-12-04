# Deployment preparation

No hosted services, accounts, billing, or deployment were created. The release is a fictional, keyless portfolio demonstration. A review target is an understandable first result in about two minutes. This has not been measured with participants.

## Local release procedure

Use the ignored password file created by [the PostgreSQL setup](PHASE1.md). From the repository root:

```powershell
docker compose --env-file .env.phase1.local -f compose.yaml -f compose.release.yaml config --quiet
docker compose --env-file .env.phase1.local -f compose.yaml -f compose.release.yaml up -d --build --wait
python scripts/check_release.py --port 18081
python scripts/check_release.py --port 18082
```

The API image serves the bundled React assets at port 18081. The separate Nginx frontend at 18082 proxies the same API. Both bind to loopback. PostgreSQL becomes healthy first, a one-shot Alembic service applies migrations next, and the API verifies the schema revision before the frontend starts. Base image digests, npm dependencies, and Python versions are pinned. Rebuild and review these pins periodically. The frontend and API run unprivileged. Pass the database URL via the host secret store. Avoid printing a rendered Compose configuration with expanded credentials.

Use `/health` for liveness and `/ready` to verify the database schema during release. On an idle free database, frequent readiness probes can keep compute warm. Use a platform liveness probe and targeted readiness checks. The retention task sweeps PostgreSQL at startup and every 60 seconds while the API runs, including when there is no session traffic. Owner requests reject expired records immediately. A running idle API can keep database compute warm, so validate free-tier usage. After a stop or suspension, physical deletion resumes on startup.

## Hosting assessment

Public documentation checked December 3, 2026. Account quotas and payment settings remain to be verified by the operator.

| Option | Free-tier constraints | Fit and cost controls |
|---|---|---|
| Render Hobby, frontend and API in one Docker service | 512 MB RAM, 750 free instance hours per workspace per month, 5 GB outbound per month, 500 Starter build minutes. Sleeps after 15 minutes idle and typically takes about a minute to wake. Filesystem is ephemeral. | Serve the bundled SPA and API on one origin. External database traffic counts as egress. Keep a payment method off the workspace so overages suspend service or builds. Confirm account requirements before provisioning. [Free services](https://render.com/docs/free) · [Pricing](https://render.com/pricing) · [Bandwidth](https://render.com/docs/outbound-bandwidth) · [Build pipeline](https://render.com/docs/build-pipeline) |
| Neon Free PostgreSQL | 1 GB per project, 100 CU-hours and 5 GB public transfer monthly per project. Compute suspends after 5 minutes idle. Pooled endpoints accept up to 10,000 client connections, while active PostgreSQL connections vary by compute. | Durable external PostgreSQL with a distinct compute cold start. Keep a small app pool. Use TLS and a direct migration connection. Verify free project quota, usage exhaustion behavior, and billing settings before releasing. [Plans](https://neon.com/docs/introduction/plans) · [Connection pooling](https://neon.com/docs/connect/connection-pooling) |
| Supabase Free PostgreSQL | 500 MB database, 5 GB egress, 60 direct or 200 pooler connections on Nano. Inactive projects may pause after about a week and need restoration. | Viable alternate database for intermittently reviewed demos if manual restoration is acceptable. Use the appropriate TLS pooler if the host lacks direct IPv6 connectivity. [Pricing](https://supabase.com/pricing) · [Connection limits](https://supabase.com/kb/troubleshooting/how-to-change-max-database-connections-_BQ8P5) · [Pausing](https://supabase.com/docs/guides/platform/free-project-pausing) |
| Cloudflare Pages Free static frontend | 500 builds per month, 20,000 files per site, 25 MiB file limit. Pages Functions use separate Workers quotas. | Static delivery avoids the frontend cold start. Pair with an external API and explicit CORS. No project database is included. [Limits](https://developers.cloudflare.com/pages/platform/limits/) |
| Vercel Hobby static frontend | Personal and noncommercial use. The limits page lists 100 GB fast data transfer and 45 minutes per build. Over-limit Hobby features can become unavailable. | Viable for a personal static portfolio. Keep FastAPI and PostgreSQL separate. It adds a cross-origin API or a proxy, so the one-service release is simpler. [Hobby](https://vercel.com/docs/plans/hobby) · [Limits](https://vercel.com/docs/limits) · [Terms](https://vercel.com/legal/terms) |
| Cloud Run container | Request-based monthly allowance at Iowa rates is 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests. Supports scale to zero. A billing account is required, and registry, build, network and database charges can be separate. | Technically compatible, but leave it out of the zero-budget primary configuration. A free allowance is not a spending cap. [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Cloud Free Tier](https://cloud.google.com/free/docs/free-cloud-features) |

**Primary configuration for approval** — one Render Hobby Free Docker service serving React and FastAPI, with Neon Free PostgreSQL. Keep `PATHFORWARD_PUBLIC_DEMO=1`, `LLM_PROVIDER=none`, provider calls disabled, and the policy approval list empty.

**Alternative for approval** — Cloudflare Pages for the static frontend, Render Free for the API, and Supabase Free PostgreSQL. Set the frontend API origin at build time and allow only the exact Pages origin on the server. Verify preflight and session operations over HTTPS. Maintain the same PostgreSQL schema and app release behavior.

## Final zero-cost account checkpoint

The public Render and Neon plan documentation was rechecked. Account dashboards and remaining allowances are still unverified. Before any approved provisioning, the account owner must check Render's actual workspace plan, remaining free instance hours, bandwidth, build minutes, absence of a saved payment method, and overage suspension behavior. On Neon, check Free plan status, the project's available storage, compute and transfer, region, and absence of paid add-ons or auto-upgrade. If either dashboard cannot establish zero-cost operation, stop. [Render free services](https://render.com/docs/free) · [Neon plans](https://neon.com/docs/introduction/plans)

The release configuration uses one Docker backend image with bundled assets, an external PostgreSQL secret URL requiring TLS, `PATHFORWARD_PUBLIC_DEMO=1`, `LLM_PROVIDER=none`, `PATHFORWARD_ENABLE_PROVIDER_CALLS=0`, and empty CORS origins, approval digests and provider keys. Apply migrations through a direct TLS connection before routing traffic. Reuse the prior image only after checking schema compatibility. Preserve database state on rollback and rehearse any necessary downgrade first.

After a separately approved push, run the standard CI workflow and manually dispatch the image audit gate. The audit is expected to block the currently scanned images. Address the [OS findings](SECURITY.md#base-image-review-requirement), then repeat the build and audit. A repository push does not authorize provisioning or deployment.

## Release and rollback

1. Obtain approval for the push and separate approval for deployment. Confirm the selected tier, regions, limits, payment settings and absence of automatic paid upgrades. Keep cloud credentials outside Git.
2. Require passing dependency, credential, backend, browser and container checks. Build the reviewed commit with the backend target. Apply migrations once with the direct database connection. For a single free web service without one-off jobs, an approved startup with `PATHFORWARD_AUTO_MIGRATE=1` can apply migrations before binding the port. Use separate migration execution for multiple instances.
3. Check readiness and run the fictional persona smoke flow, ownership and deletion checks. Confirm real policies remain referrals and that the public UI has no free-text or open numeric fields.
4. If verification fails, take the service out of rotation. Redeploy the prior image only if it is compatible with the current schema and readiness gate. For an incompatible schema, test and approve an explicit downgrade or restore first. The quota table downgrade would discard quota history, so keep provider calls disabled throughout a rollback.
5. Stop the local test stack with `docker compose --env-file .env.phase1.local -f compose.yaml -f compose.release.yaml stop`. This preserves the disposable database volume.

## Release-candidate operator checklist

The intended release uses Render Free for a fictional demo and Neon Free for PostgreSQL. The public plan documentation was checked on December 3, 2026. Confirm the actual workspace and project allowances and payment settings at the account checkpoint above. Provisioning and deployment require separate approval. [Render](https://render.com/docs/free) · [Neon](https://neon.com/docs/introduction/plans)

1. After approval and successful release checks, create a Neon Free PostgreSQL 17 project. Keep a direct TLS connection string in the operator's approved secret store. Apply Alembic with that connection, then run the schema comparison. The hosted service may use a separate TLS pooler URL. Use the SQLAlchemy scheme `postgresql+psycopg://` and provider-supported TLS parameters.
2. Connect Render Web Service to the approved revision with automatic deployments disabled. Select Free, Docker, repository root, `Dockerfile`, and its final `backend` target. Use the image's default command and Render's injected `PORT`. This single container serves React and FastAPI on one origin.
3. Set `DATABASE_URL` through the Render secret environment, `PATHFORWARD_PUBLIC_DEMO=1`, `LLM_PROVIDER=none`, and `PATHFORWARD_ENABLE_PROVIDER_CALLS=0`. Keep keys, approval digests and cross-origin allowlists empty. Leave `PATHFORWARD_AUTO_MIGRATE=0` after a direct migration. If direct operator migration is unavailable, use the approved single-service startup migration procedure above.
4. Configure `/health` for liveness and check `/ready` on release. Verify TLS, cold-start recovery, expected rate limiting, fictional presets, mocked example labels, blocked legacy and unrestricted extraction routes, owner access, expiry and deletion. Inspect platform edge logs with fictional markers before any wider exposure. The API intentionally uses process-local request limits and rejects proxy-supplied client identity.
5. Record the approved revision and built image identifier. If verification fails, remove the deployment from service and follow the rollback steps above. Hosted CI and provider-specific behavior await access and authorization.

### Hosted reverse-proxy release gate

On the approved hosted endpoint, verify HTTPS, liveness and readiness through the actual edge. Exercise fictional screening and owner deletion. Check effective per-peer and global rate limits with representative clients and a controlled burst. Confirm HTTP 429 is distinguishable from backend failures, client-supplied forwarding headers cannot bypass limits, and edge logs exclude ownership tokens and intake. A proxy may map users to one shared peer limit. Record the observed behavior before opening access. Keep full-chain findings visible in release review.
