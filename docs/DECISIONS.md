# Engineering decisions

## Phase 0 repairs

- Keep the existing React and FastAPI application and local seed catalog. Run intake synchronously and deterministically. Keep the result URL so the wizard can navigate and reload without re-running screening.
- Keep stable fixture IDs and criterion values. Remove agency fields, placeholder links and verification timestamps. Require a synthetic label at load time. The graph and embedding artifacts remain offline.
- Treat missing facts as unknown and gate matches on every mandatory criterion being true. Explicit county selection controls LA County demo scope. Normalize legacy rent and cash-flow tokens. Keep legal and business licensing separate.
- Store only the computed result with a server-issued owner token. Require the token for reads and deletes, send it in the authorization header, and keep it in per-tab session storage. Protect API responses from caching. Expire results after 15 minutes with periodic cleanup and cap storage at 256 results. This design is for a local, single-worker demo.
- Keep model code out of deterministic intake. Future extraction will use configurable OpenAI Structured Outputs as the primary provider and configurable Gemini for comparison. Confirm consequential facts before they enter screening. Phase 0 adds no OpenAI integration.

## Phase 1 foundation

- Keep real-provider drafts and the Phase 0 synthetic catalog on separate entry points. The optional PostgreSQL API accepts typed synthetic facts. It stores electricity and gas provider and account facts independently.
- Pin every session to immutable-by-application policy definitions identified by program, version, and a canonical content digest. Same-version content changes fail closed. The deployment allowlist is empty by default. An authorized human must approve an exact digest before applying a draft outside an offline preview.
- Use an allowlisted YAML interpreter with explicit operators and a bounded parser. Missing facts produce unknown. Referrals handle unapproved or stale versions, unsupported programs, and incomplete exceptions. Return the exact policy version and official source URLs alongside deterministic reasons.
- Use PostgreSQL session-row locking, optimistic revisions and per-session mutation keys for atomic updates and retry handling. Session creation allocates a fresh ID. Hash owner tokens in storage, expire sessions after 15 minutes, and cascade deletion to all household records. Run physical expiry cleanup while the API is running.
- Freeze benchmark cases and labels in separate files with a SHA-256 manifest before evaluator implementation. Keep the held-out split out of regular CI regression runs.

## Phase 2 decisions

- Derive questionnaire dependencies from pinned YAML rule trees. Keep prompts and sensitivity/burden metadata separate from eligibility rules. The static comparator uses fixed ordering with the same skip logic and stopping rule.
- Keep the conversation keyless and synthetic by default. Give fictional program definitions a reserved ID namespace, omit official sources for those examples, and label outcomes as fictional. Continue to require an explicitly approved exact digest for provider drafts.
- Prefer the conversation when PostgreSQL is configured. Keep the legacy wizard and result routes for installations without PostgreSQL and sessions already using the Phase 0 flow. Use owner-protected session state for recovery. Record structured answers and their question events in the same transaction.
- Keep provider adapters behind a server opt-in and injectable transport. Separate extraction from confirmation and all screening operations. Reserve each provider attempt under the session row lock, release the lock before the call, and check the revision again before serving proposals. Store a count and confirmed structured facts rather than provider text.

## Phase 3 decisions

- Keep the public mode fictional and keyless by construction. Enforce preset creation and closed numeric choices in the API, clear real-policy approvals, and disable the extractor and legacy paths. The browser reflects those restrictions rather than relying on a warning alone.
- Add one same-origin ASGI boundary for request size, body deadline, rate limits and sanitized errors. Use PostgreSQL minute/day quota rows across sessions for provider spending control. Keep all session-specific writes inside the existing optimistic locking and ownership model.
- Use Gemini as the only eligible live extraction provider in this phase. Require explicit free-tier confirmation and the documented model before making calls. Preserve OpenAI Structured Outputs in the provider interface and mock tests. Retain keyless intake as the default.
- Eliminate the React Router dependency by using native navigation for the three existing routes. Use axe and Playwright for repeatable regression checks. Reserve any conformance claim for manual assistive-technology testing and participant feedback.
- Package one backend image that can serve the built frontend, and a separate Nginx frontend target for local verification. Keep PostgreSQL external to the app image. Pin build bases and dependencies, gate readiness on Alembic, and prefer a single-origin Render and Neon portfolio setup if deployment is approved.

## Phase 4 decisions

- Preserve the existing case and label hashes. Report its visible holdout as a visible reference split. Independent case generation, labels and custody remain outside the implementation workspace.
- Keep categorical-first ordering an offline experiment until an independent comparison and privacy/usability review. The request API accepts only the established static and adaptive strategies.
- Compare policy edits with isolated fictional YAML and deliberately reuse known facts. Record manual edits and observed dispositions rather than estimated maintenance time.
- Keep the public extraction examples read-only and labeled mocked. The backend serves a preset catalog with no model call or session update. Live Gemini remains an explicitly confirmed free-tier development path.
- Measure load with keyless loopback containers and the existing rate limits. Keep deliberate throttling visible in results. Make no performance tuning change on the strength of these short local runs.

## Phase 4 release validation

Keep the original benchmark and short performance artifacts immutable. Publish repeated public-mode and isolated capacity measurements separately. The production peer limit stays in place for public-mode tests, and the capacity stack has a higher local limit, an internal network and a disposable database.

Use a custodian-operated concealed benchmark harness with an external manifest and pinned policy snapshots. Publish aggregates through the reviewer after the implementation is frozen. Existing visible labels validate the harness mechanics only.

Treat package and container OS advisory checks as distinct release gates. The optional hosted image workflow archives reports and fails on critical and fixable high findings in the scanned images. Hosted provisioning and real-policy activation require separate review and approval.

## Release candidate under feature freeze

Keep the existing application and deployment shape. Use the digest-pinned Python 3.12 Alpine runtime with binary wheels and stable-branch security updates. Refresh the pinned Node 22 build stage. Patch the stable unprivileged Nginx package, remove unused dynamic modules, and preserve the original proxy configuration. The repository pins the base digests. Alpine security indexes may advance, so final image IDs and scan evidence identify the tested builds.

Prepare the reviewer ZIP from the local remediation commit using Git archive. Exclude the historical screenshot and generated legacy embedding array. Include the project instructions, design plan, benchmark data and raw results. Scan the archive as a separate deliverable.

## Independent review corrections

Compare fixed-order and adaptive ranking within one shared policy-dependent question selector. Preserve the raw strategy identifiers and results. Display the pinned version via native result-card details. Sweep expired PostgreSQL rows throughout the running application lifespan, independent of new sessions. The provider factory continues to allow only gated Gemini or keyless operation. Both adapters use direct HTTP through `httpx`.
