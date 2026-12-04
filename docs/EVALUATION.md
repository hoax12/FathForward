# Evaluation evidence

## Frozen screening set and question burden

The 60-case evaluation set contains 40 development cases and a visible 20-case holdout. Labels were accessible during implementation. Both question strategies matched 40/40 development target dispositions. The held-out evaluator matched 20/20. These are synthetic outcomes. Static ordering asked 459 questions and adaptive ordering asked 461. See [per-case burden and policy change effort](PHASE2_REVIEW.md). The seven referrals requiring human verification are itemized in [provisional review](PROGRESS.md#phase-1-provisional-review).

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

The Responses adapter retains strict Structured Outputs and mocked schema, error, refusal and timeout coverage. Runtime configuration selects only the verified-free-tier Gemini path or keyless mode. Live OpenAI compatibility and comparative performance are pending. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)
