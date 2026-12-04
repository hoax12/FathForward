# Evaluation evidence

## Frozen screening set and question burden

The 60-case evaluation set contains 40 development cases and a visible 20-case holdout. Labels were accessible during implementation. Both question strategies matched 40/40 development target dispositions. The held-out evaluator matched 20/20. These are synthetic outcomes. Fixed-order policy-dependent questioning asked 459 questions and adaptive ordering asked 461. See [per-case burden and policy change effort](PHASE2_REVIEW.md). The seven referrals requiring human verification are itemized in [provisional review](PROGRESS.md#phase-1-provisional-review).

## Gemini smoke test

The candidate is `gemini-3.1-flash-lite`. The official table lists free input and output under Standard free-tier usage. The account's tier, model availability, region and RPM, TPM and daily limits must be confirmed in AI Studio with billing disabled before enabling a controlled run. Google describes product-improvement use and possible human review for unpaid content, so use only the bundled fictional messages. [Model](https://ai.google.dev/gemini-api/docs/models) · [Pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) · [Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) · [Terms](https://ai.google.dev/gemini-api/terms)

The candidate environment keys are listed in [the example configuration](../.env.example). Start only the loopback nonpublic development API with approved credentials, confirmed free tier, and the same model and limits in both shells. From `backend`, run:

```powershell
python -B -m ai.live_smoke
python -B -m ai.live_smoke --live --port 8000
```

The first command validates 18 fictional messages offline. The second uses the local authenticated API and shared quotas, paces requests below the configured RPM, and stops on provider 429, local budget exhaustion, or disabled mode. It produces aggregate field precision/recall, schema compliance, invalid proposal-response rate, unsupported and injection slice results, overwrite checks, refusal/failure rates, latency quantiles, and request/token usage where available. When a denominator is empty, the corresponding metric is null. Latency includes the bounded retries. Keep this smoke set separate from a future evaluation benchmark.

Observed here: 18 planned messages, 0 upstream requests, and $0 API expenditure. The live command reported the configuration blocker. No live precision, recall, latency, refusal rate, token count, or quality comparison is available.

## OpenAI

The Responses adapter retains strict Structured Outputs and mocked schema, error, refusal and timeout coverage. Both adapters call provider HTTP endpoints through `httpx`. The environment-based factory intentionally selects only the verified-free-tier Gemini path or keyless mode. Setting OpenAI environment variables does not enable the OpenAI adapter. Live OpenAI compatibility and comparative performance are pending. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)

## Phase 4 comparison

The original 60 cases and labels are unchanged. The split contains 40 development cases and 20 cases in a visible holdout. The separate [independent evaluation protocol](INDEPENDENT_EVALUATION.md) targets approximately 24 concealed cases and requires independent reviewers and label custody. The release ZIP reviewer reproduced the three visible-set comparisons. The concealed evaluation is still pending.

The baseline uses a fixed fact order with the same policy dependency machinery, skip logic and stopping rule as the adaptive selector. The comparison measures ordering within that shared implementation. All measured arms used the same pinned policy information in offline preview, date, available facts, and scripted response oracle. Each case's correctness refers to its target program. Prompt counts cover the full policy catalog. Corrections were zero by fixture design. No inference or network calls were made by any measured arm.

| Arm | Exact target dispositions | Definitive coverage | Correct abstentions | Prompts | Sensitive prompts | Skips | Offline P50 / P95 ms |
|---|---:|---:|---:|---:|---:|---:|---|
| Fixed-order policy-dependent questioning | 60/60 | 50/60 | 10/10 | 668 | 262 | 3 | 1.511 / 1.689 |
| Adaptive structured (current) | 60/60 | 50/60 | 10/10 | 670 | 264 | 5 | 1.516 / 1.796 |
| Categorical-first (offline only) | 60/60 | 50/60 | 10/10 | 668 | 262 | 3 | 1.624 / 3.288 |
| LLM-only research comparator | 0 run | — | — | — | — | — | — |
| Adaptive conversational + deterministic screening | 0 run | — | — | — | — | — | — |

Each measured arm had 0 false positives among 18 expected negatives and 0 false negatives among 32 expected positives. All matched 40/40 development and 20/20 visible-holdout references. The seven human-verification referrals were matched separately (7/7); they are referrals, with eligibility unadjudicated. The other 53 cases matched 53/53. The offline durations are single-process measurements from loaded YAML, and exclude UI, network, model, and human response time.

Per-scenario error analysis found no target disposition mismatches. LA-048 and LA-049 were the only cases with different question counts between current adaptive and categorical-first. The categorical-first experiment deferred household size and income only when all affected decisions also had an open categorical alternative. This avoided each unanswered household-size prompt once assistance was confirmed. The candidate matched static burden across the visible set. Generalization and the effect of asking a sensitive assistance question sooner remain open. The production selector is unchanged.

### Policy maintenance exercise

The experiment made isolated fictional YAML edits and replayed the same answers. The static comparator uses a fixed fact order with dependency-derived skip logic, so it has the same YAML workflow as the adaptive selector. Neither needed manual questionnaire or runtime edits with existing typed facts.

| Change | Manual file and rule edits | Static / adaptive prompts |
|---|---|---:|
| Baseline | `demo-electric.yaml` as supplied | 5 / 5 |
| Numerical threshold | One existing YAML file. New version and one two-person income threshold change from 42,000 to 41,000. | 5 / 5 |
| Conditional requirement | One existing YAML file. New version and one additional meter criterion in the fictional eligibility group. | 4 / 4 |
| Overlapping program | One additional YAML file, `demo-gas.yaml`, with a provider gate and eligibility branches. Several input facts overlap. | 7 / 7 |

The measured work was the number of file and rule edits, with no human time study. Review source evidence, update the digest/version and regression cases, and obtain human approval for any real policy change. New fact types would also require registry, schema and UI changes. That was outside these variations.

### Reproduction and live blocker

From `backend`:

```powershell
python -B -m policy.comparative_eval --output comparison-review.json
python -B -c "from policy.maintenance_experiment import run; print(run())"
python -B -m policy.benchmark --split held-out
python -B -m ai.live_smoke
python -B -m ai.live_smoke --live
```

The fictional extraction fixture check passed with 18 messages. The live command stopped before any outbound call because Gemini credentials and free-tier confirmation were absent. Both live comparison arms are unmeasured, and larger independently labeled extraction data remains pending. Quota and fallback results in the regression suite are mocked model coverage. API spend for this phase was $0. The [raw evidence index](../benchmark/phase4/README.md) links the case traces and container performance results.

## Release review

Recounted the preserved per-case outputs for all three strategies. Each matched 60/60 frozen labels, produced 50/60 definitive outcomes, and correctly abstained on 10/10 cases with non-definitive labels. The false-positive and false-negative denominators were 18 negative and 32 positive labels, with zero in either error category. The 40 development and 20 visible holdout cases came from the same frozen dataset. Fixed-order policy-dependent questioning used 668 prompts and 262 sensitive prompts, adaptive used 670 and 264, and categorical-first used 668 and 262. Adaptive questioning did not outperform fixed-order policy-dependent questioning. Neither approach demonstrated a maintenance advantage across the tested threshold, conditional requirement and synthetic program edits. Categorical-first eliminated two extra prompts on LA-048 and LA-049 in this experiment. Its general performance remains unmeasured.

The independent 24-case concealed benchmark requires a custodian and an independently labeled packet. The release harness was tested with visible fixtures. Live provider outcomes, human policy verification and usability results remain pending. See [External validation](EXTERNAL_VALIDATION.md).
