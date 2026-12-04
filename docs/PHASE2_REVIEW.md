# Phase 2 question burden review

40 frozen development cases. The visible holdout was accessible during implementation. A sensitive prompt is marked avoidable in hindsight if it was unanswered or removing only its answer preserves all final catalog dispositions. This does not prove the answer was avoidable before it was asked. Counts for different facts can overlap.

The static label is shorthand for fixed-order policy-dependent questioning. Both strategies share the policy dependency machinery, skip logic and stopping rule.

| Case | Static | Adaptive | Static sensitive prompts | Adaptive sensitive prompts | Static avoidable in hindsight | Adaptive avoidable in hindsight |
|---|---:|---:|---:|---:|---|---|
| LA-001 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-002 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-003 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-004 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-005 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-006 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-007 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-008 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-009 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-010 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-011 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-012 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-013 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-014 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-015 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-022 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-023 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-024 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-025 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-026 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-027 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-028 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-029 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-030 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-031 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-032 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-033 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-034 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-035 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |
| LA-036 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-043 | 9 | 9 | 2 | 2 | - | - |
| LA-044 | 9 | 9 | 2 | 2 | - | - |
| LA-045 | 12 | 12 | 5 | 5 | dependent_claim, care_benefit, recent_unemployment, household_size, annual_income | dependent_claim, care_benefit, household_size, recent_unemployment, annual_income |
| LA-046 | 12 | 12 | 5 | 5 | dependent_claim, care_benefit, recent_unemployment, household_size, annual_income | dependent_claim, care_benefit, household_size, recent_unemployment, annual_income |
| LA-047 | 7 | 7 | 2 | 2 | - | - |
| LA-048 | 8 | 9 | 2 | 3 | - | household_size |
| LA-049 | 8 | 9 | 2 | 3 | - | household_size |
| LA-057 | 12 | 12 | 5 | 5 | dependent_claim | dependent_claim |
| LA-058 | 10 | 10 | 5 | 5 | care_benefit | care_benefit |
| LA-059 | 12 | 12 | 5 | 5 | care_benefit | care_benefit |

Totals (static, adaptive): prompts 459, 461. Sensitive prompts 185, 187. Hindsight-avoidable sensitive prompts 43, 45.

The only burden differences were LA-048 and LA-049. After the gas branch resolved or was skipped, adaptive ranking asked for household size before checking categorical assistance. Each case lacked a size and later confirmed the categorical route. Static ordering established that route first, so it skipped the income branch. Each strategy reproduced 40/40 development labels. No ranking change was made.

The existing policy-change regression exercised three synthetic edits. A threshold change required one scalar edit in one YAML document. A conditional change required one subtree in one YAML document. The overlapping program required one new YAML document. All reused typed facts, so each required zero selector, evaluator, or UI code edits. These counts describe the implementation edits in the experiment. Human review, a new version or program ID, and regression case updates remain part of the real policy workflow.

Reviewed the Phase 2 transaction boundaries. Fact confirmations and their answer events commit together. Each extraction attempt reserves quota under the owner session lock, then releases the lock before networking. Proposals are ephemeral and the revision is checked again before returning them. PostgreSQL tests verify that unapproved real policies return referrals, preview and approval are rejected in client payloads, and ownership applies to reads, writes, and deletion.

See [Phase 1 review](PROGRESS.md#phase-1-provisional-review) for the seven cases requiring human verification. The 60-case benchmark is a frozen evaluation set with a visible holdout.
