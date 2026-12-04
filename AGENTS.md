# PathForward 2.1 — Engineering Instructions

## Project objective

Redesign the existing PathForward prototype into a trustworthy,
accessible utility assistance navigation product for LA County households.

The project demonstrates full-stack engineering, conversational AI,
policy-as-code, responsible AI, evaluation and user-centric development.

## Source of truth

- Read docs/MASTER_PLAN.md before implementation.
- Read the existing code before proposing changes.
- Record architectural decisions in docs/DECISIONS.md.
- Maintain docs/PROGRESS.md after every phase.
- Existing README and CLAUDE.md claims must be verified against code.

## Engineering principles

- Modify the existing repository instead of rebuilding unnecessarily.
- Work on one implementation phase at a time.
- Preserve working functionality unless replacement is justified.
- Prefer simple, maintainable solutions over additional frameworks.
- Use React, TypeScript, FastAPI, Pydantic and PostgreSQL.
- Use SQLAlchemy and Alembic for database management.
- Keep the application a modular monolith.

## AI boundaries

- LLMs may extract and propose typed user facts.
- Consequential facts require user confirmation.
- LLMs must never determine eligibility or modify policy rules.
- Use deterministic explanations for screening outcomes.
- Support structured intake without any API key.
- Evaluate OpenAI structured outputs against Gemini.

## Policy correctness

- Use three-valued logic: TRUE, FALSE and UNKNOWN.
- Missing information must never silently become false.
- Never invent eligibility rules, sources or verification dates.
- Policies require official sources and explicit versions.
- Unsupported, stale or incomplete policies require referral.
- Keep electricity and gas providers as separate facts.

## Security and privacy

- Never commit credentials or expose API keys.
- Never log sensitive user intake.
- Use synthetic profiles in the public portfolio demo.
- Validate model outputs and treat external content as untrusted.
- Require session ownership checks, retention limits and deletion.
- Do not deploy or provision paid resources without approval.

## Testing and evaluation

- Reproduce bugs before fixing them wherever possible.
- Write regression tests for every confirmed defect.
- Run relevant tests after each implementation change.
- Freeze benchmark labels before implementing the new engine.
- Never modify ground truth to improve benchmark results.
- Report failures, denominators and limitations honestly.
- Never fabricate performance metrics or user feedback.

## Workflow

For every phase:
1. Inspect relevant code.
2. Propose a small implementation plan.
3. Implement only the approved phase.
4. Run tests and review changes.
5. Update documentation.
6. Report changed files, results, blockers and next steps.

Do not automatically continue into the next phase.