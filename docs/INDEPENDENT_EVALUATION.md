# Independent evaluation protocol

Status: protocol ready. Independent authors, label reviewers, and a custodian have yet to be assigned. No unseen cases have been authored, accessed or scored for this phase. The existing 60 cases and visible holdout remain frozen and separate.

## Target design

Ask an independent author to prepare approximately 24 fictional cases. Use a mix of numerical boundary pairs including equality and one unit above/below, contradictory or corrected statements, account or meter exceptions, categorical alternatives, skips and unknowns, and unsupported providers. Distribute cases across electricity and gas, overlaps and clear negative cases. Reserve a separate human-verification cohort for unresolved evidence. Never count uncertain policy interpretations as established true or false ground truth.

Record one case ID, synthetic scenario text, structured answer oracle, intended correction/skip events, evaluation date and applicable program set. Record expected decisions separately by case and program. Label each from dated official provider material, with a source locator, inclusion/exclusion rationale and documented limitations. Verification referrals can have an expected route without adjudicating eligibility. Authors and reviewers must use the official source materials and explicitly synthetic policy-change materials when applicable. They must not generate expected answers using PathForward, the engine, or any candidate model.

## Custody and independence

1. An author and a second independent reviewer settle discrepancies or mark the case for human policy verification.
2. A custodian stores cases, labels and review annotations in a private location outside this workspace and outside developer or agent access. Give the implementation team this protocol and an empty schema only.
3. Freeze the files, approved source snapshots, evaluator artifact, scoring definitions, and their SHA-256 digests before testing. The custodian runs the frozen code in a disposable environment or passes the inputs only to a controlled runner. Keep the label join in the custodian's environment. Do not place unseen cases in this repository or CI.
4. Return aggregate distributions and counts to the implementation team. Keep identity-bearing per-case trace and label reports with the custodian. If individual errors are disclosed to guide development, retire the affected cases from any future unseen evaluation.
5. Record reviewer roles, document versions, dates, exclusions, and counts. Leave outcome fields blank until the process runs.

## Empty exchange schema

| File | Required content |
|---|---|
| Cases | `id`, `as_of`, `programs`, fictional narrative, structured answer oracle and replayable confirmation/correction/skip events. |
| Labels | `id`, program/version, expected disposition, source locator and rationale, reviewer status, and `human_verification` flag. |
| Outcome | Frozen artifact ID, arm, case/program dispositions, event counts, timing, spend, failures and provider metadata if applicable. |

## Equivalent comparison

Give each arm the same pinned source evidence, program scope, dated facts and answer oracle. Static and adaptive structured paths receive the same scripted answer when a fact is requested. Conversational extraction may propose facts from the same fictional narrative and confirmations still apply. A future LLM-only arm is a research comparator in the isolated custodian runner. It receives the same evidence and available facts, returns research-only decisions and abstentions, and stays isolated from PathForward eligibility, approvals and user results. Run model arms only under confirmed Gemini free-tier settings within limits.

Record exact dispositions and class counts. Report false positives and false negatives among definitive labels, abstentions separately, and the rate of definitive claims when abstention was expected. Report coverage, appropriate abstention, prompts, sensitive prompts, corrections, model requests/failures, latency and API expenditure with denominator and reason for missing values. Report the verification cohort separately.
