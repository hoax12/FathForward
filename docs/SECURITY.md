# Security and accessibility readiness

## Verified controls

- Session owner tokens are verified in the API, hashed for database storage, and kept in tab storage. Sessions expire after 15 minutes. PostgreSQL tests exercise unauthorized reads and changes, deletion and cascading removal, concurrent revisions, idempotency, rollback, and immutable policy pins.
- API writes accept JSON bodies up to 8 KiB with a 10-second body-read deadline. Process-local client and global request limits return HTTP 429. Do not trust arbitrary forwarding headers. The container turns off access logs and proxy-header processing. Behind the public proxy, the per-client limit may effectively be shared.
- CORS is same-origin by default. An explicit origin allowlist enables specific methods and headers without credentialed CORS. API failures are sanitized. Responses discourage caching, framing, MIME sniffing and referrer leakage.
- Public mode requires one of three fictional presets and restricts numeric edits to a small list of example values. It disables free-text extraction, the legacy API and legacy UI, and API documentation. It ignores real-policy approval configuration. Real policies remain referrals and example outcomes are labeled fictional.
- Extraction validates closed fact sets and types, rejects malformed proposals, separates confirmation from model output, and refuses proposals for confirmed facts. Atomic per-session and shared PostgreSQL quotas bound attempted upstream calls. HTTP 429 stops immediately. Timeouts, retries, refusals and outage handling were exercised against mocks. Raw input, credentials, and tokens are excluded from application error messages and telemetry. Free-tier provider data handling still applies to any future approved sandbox calls.
- Removed React Router and its DOM wrapper. The former SSR hydration and model-data redirect paths were unused, but URL matching had browser exposure. Three fixed routes now use ordinary browser navigation. npm audit and pip-audit reported zero known findings for the scanned sets. The secret-pattern scan flagged zero files.

## Accessibility and coverage limits

Playwright exercised keyboard activation, answer focus, result-heading focus, named form controls, loading/error announcements, reload and expiration. Axe reported no violations in the tested views at 390, 768, and 1440 CSS pixels. The status text conveys outcome independently of color. Automated checks do not establish WCAG conformance. Run the manual assistive-technology and usability study before making accessibility claims.

## Review gates

- Do not expose real household intake or activate real-provider screening until policy review, retention and abuse controls, and a deployment-specific security assessment are complete. Public portfolio mode is fictional and keyless.
- A free-tier Gemini project and its policy/region terms have yet to be confirmed in an account. Keep live extraction disabled until then.
- Request limits are process-local outside the provider quota. Dedicated edge throttling, host TLS configuration, infrastructure access logging review, and proof of zero-cost account configuration remain predeployment checks. Hosted CI execution remains unverified. The local OS scan below establishes an additional release gate.
- The credential scan checks common formats in the current worktree. It is not a Git-history or secret-store audit.

## Base-image review requirement

The Python and npm scans cover language dependency locks. The local Trivy 0.69.3 OS scan used exported Linux x86-64 images, a read-only archive, no Docker socket, and an offline scan after downloading the advisory database. The stored database metadata reports an update at 2026-12-04 01:13 UTC (December 3 Pacific time). Counts below are package advisory findings, not unique CVEs or proven exploitability. [Scanner method](https://trivy.dev/docs/latest/target/container_image/) · [Scan summary and raw findings](../benchmark/phase4/release_os_scan/)

| Image | Critical | High | High/critical rows with a fixed version |
|---|---:|---:|---:|
| Node build base | 6 | 46 | 27 |
| Python base | 2 | 92 | 6 |
| Nginx base | 5 | 28 | 33 |
| PostgreSQL local image | 1 | 73 | 2 |
| Built API image | 2 | 92 | 6 |
| Built frontend image | 5 | 28 | 33 |

The Nginx container directly serves requests and is blocked by multiple fixable Nginx findings. The primary single-service deployment serves React from FastAPI and would omit that Nginx image. This does not clear the API image, whose critical rows concern SQLite and zlib packages. Trivy listed no fixed version for those two rows in this image. PathForward uses PostgreSQL for application persistence, but package presence and the database choice alone cannot establish reachability. The local PostgreSQL image also has an unresolved critical libxml2 row. The Node findings primarily affect build-time exposure. The scanning check found the currently advertised compatible Python, Nginx and PostgreSQL tags resolving to the same pinned digests.

Before release, refresh and rescan compatible images or apply reviewed package fixes, then record an authorized risk decision for any remaining severe findings. Keep hosted TLS, proxy logging, throttling and kernel patching as separate controls. The on-demand hosted workflow is prepared to retain a scan artifact and fail the image gate on critical or fixable high/critical findings. It has not run remotely.

```powershell
python -B scripts/scan_release_images.py --output C:/pathforward-audit/new-image-scan --gate
```

## Final local log and ownership probes

`python -B scripts/audit_release_logs.py` passed on the local public API, frontend proxy, PostgreSQL container and temporary keyless development service. The probe checked unique fictional intake markers, an actual ephemeral session token and the local database password for literal disclosure. It exercised public free-text restrictions, extra-field rejection, owner authorization, expiration and deletion. The PostgreSQL integration suite separately passed concurrency with atomic rollback, expiry purge, cascade deletion, extraction ownership and exact policy pinning. These probes cover exercised traffic in the local environment. Current npm and pinned Python dependency audits reported zero known findings, and `pip check` passed. Operating-system findings remain open as documented above.

## Release-candidate rescan

Both rebuilt runtime images had zero high or critical OS-package rows using the same Trivy advisory database snapshot as the baseline. This is a scoped result for the scanned Linux x86-64 image IDs. The OS scan covers package metadata and does not establish coverage of vendored libraries inside Python wheels or the host kernel. Lower-severity rows remain in the raw reports.

| Image | Critical / high before | Critical / high after |
|---|---:|---:|
| Backend runtime | 2 / 92 | 0 / 0 |
| Frontend runtime | 5 / 28 | 0 / 0 |
| Node build base | 6 / 46 | 1 / 30 |
| Python base | 2 / 92 | 0 / 23 |
| Unpatched Nginx ancestor | 5 / 28 | 5 / 28 |
| Local PostgreSQL | 1 / 73 | 1 / 73 |

The API moved to supported Alpine Python 3.12 and applied stable-branch updates. Dependency installation used binary wheels. Debian slim Trixie had 54 high and zero critical rows without additional patching. The mainline Nginx candidate had 26 high and one critical row before patching. Keeping stable Nginx and applying vendor updates installed `nginx 1.30.8-r1` and `brotli-libs 1.2.1-r0`. Removing unused GeoIP, image-filter, njs and XSLT modules also removed unneeded parser packages. The original proxy configuration and unprivileged runtime user were retained. [Alpine support](https://alpinelinux.org/releases/) · [Base candidates](../benchmark/release-candidate/base-options/) · [Per-advisory runtime review](../benchmark/release-candidate/runtime-advisories.csv) · [Final raw scans](../benchmark/release-candidate/final-os/)

The full-chain gate still exits nonzero. Its scope includes the unpatched base inputs and local PostgreSQL. Node's build-only critical `CVE-2023-45853` in `zlib1g` and the local database's critical `CVE-2026-6653` in `libxml2` have no scanner-listed fixes for the installed versions. The raw base scan records fixable findings for other packages. Treat Node as a build-chain review item and PostgreSQL as a local database risk. Confirm managed PostgreSQL patching during hosted review. The Nginx ancestor findings have vendor fixes reflected in the final image. The hosted bundle uses the API image and a managed database. All rows remain visible, and the full-chain gate still requires remediation or an authorized scope review.

The rebuilt release again passed public and keyless privacy probes. The npm and pinned Python advisory scans reported zero known findings, and the scoped credential check found no matching patterns. Manual assistive technology and hosted edge validation remain pending.

## Retention and hosted edge checks

PostgreSQL retention sweeps at startup and every 60 seconds with no request traffic. Expired sessions become inaccessible immediately and their owned rows are physically removed by the next successful sweep. Downtime, suspension or database unavailability can delay physical deletion. A failed sweep logs a generic error and retries at the next interval.

The actual reverse proxy, client identity handling and rate limits remain release gates independently of the final-runtime scan. Both final runtime images and the separate build and local database findings remain documented above.
