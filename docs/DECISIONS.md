# Engineering decisions

## Phase 0 repairs

- Keep the existing React and FastAPI application and local seed catalog. Run intake synchronously and deterministically. Keep the result URL so the wizard can navigate and reload without re-running screening.
- Keep stable fixture IDs and criterion values. Remove agency fields, placeholder links and verification timestamps. Require a synthetic label at load time. The graph and embedding artifacts remain offline.
- Treat missing facts as unknown and gate matches on every mandatory criterion being true. Explicit county selection controls LA County demo scope. Normalize legacy rent and cash-flow tokens. Keep legal and business licensing separate.
- Store only the computed result with a server-issued owner token. Require the token for reads and deletes, send it in the authorization header, and keep it in per-tab session storage. Protect API responses from caching. Expire results after 15 minutes with periodic cleanup and cap storage at 256 results. This design is for a local, single-worker demo.
- Keep model code out of deterministic intake. Future extraction will use configurable OpenAI Structured Outputs as the primary provider and configurable Gemini for comparison. Confirm consequential facts before they enter screening. Phase 0 adds no OpenAI integration.
