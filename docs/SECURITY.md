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
- Request limits are process-local outside the provider quota. Dedicated edge throttling, host TLS configuration, infrastructure access logging review, and proof of zero-cost account configuration remain predeployment checks. Base-image operating-system vulnerability scanning and hosted-CI execution remain unverified.
- The credential scan checks common formats in the current worktree. It is not a Git-history or secret-store audit.

## Base-image review requirement

The Python and npm scans cover language dependency locks. Before a hosted release, scan the exact Linux digests of the Python, Nginx, Node build, and PostgreSQL bases and the final API and frontend images with an up-to-date local OS advisory scanner. Record image digests, database freshness, architecture, severity, fix status and runtime reachability. Resolve fixable high/critical runtime issues or require documented human review before release. Rebuild and rescan pinned images after updates. Host runtime and kernel patching remain separate deployment controls. No OS-layer scan result is implied by the dependency scans.
