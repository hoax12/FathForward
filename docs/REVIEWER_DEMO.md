# Reviewer demo

Start the [local release](DEPLOYMENT.md) and open the frontend at `http://127.0.0.1:18082`.

1. Choose **Alex**. Confirm primary residence, two residents, and the fictional $32,000 annual-income option. See the preliminary fictional credits and real-provider referrals. Correct the income to the fictional $70,000 option. Skip the newly relevant gas-account question and screen again. Expand **Policy details** to see the pinned version and find the official link on a provider referral card. Use the deletion control when done.
2. Open **Mocked AI extraction examples** and choose among three server-approved fictional inputs. The examples show separate providers, explicit monthly-to-annual normalization and conflicting household size. Outputs are labeled **Mocked proposals**. They stay separate from the active session and require no model request.

The mock pane reads a fixed server catalog and contains no free-text submission or confirmation controls. It is available alongside the keyless public demo. A live preview would require a separately approved free-tier sandbox, verified project and model limits, and a server-only selection of the same predefined messages. Public release mode remains keyless with provider policies on referral.

## Capture the reviewer walkthrough

From the repository root, start the documented loopback public release. Then run the following in PowerShell with Edge installed. The Playwright script exercises all three fictional personas, records Alex in a clean 1440 × 1000 browser viewport and captures desktop and 390 CSS pixel mobile screenshots. It talks to the real local API and uses the application's existing mocked-example panel.

```powershell
Set-Location frontend
npm ci
npx.cmd playwright install ffmpeg
node scripts/record-reviewer-demo.mjs --verify-only
node scripts/record-reviewer-demo.mjs
```

The [video](demo/pathforward-demo.webm) is 74.8 seconds at 1440 × 1000. It is silent and has a separate [narration script](demo/NARRATION.md). The demonstration includes a confirmed-answer correction, an unanswered gas-account question, official provider referral links and pinned policy versions. Public free-text extraction and blank sessions remain unavailable. For deployment, follow the [release gate checklist](DEPLOYMENT.md#reviewer-demo-hosting-checkpoint).

## Local verification

The packaged public application was started with both provider keys absent inside the API container. Readiness, fictional screening, public request guards and deletion passed on ports 18081 and 18082. Alex exercised adaptive questioning, a correction, a skip, changed screening, an unknown outcome and an official referral. Jordan and Sam completed screening and deletion in a mobile viewport. Sam had no positive screening result. Policy-version disclosure worked for all three personas.

All 11 Edge Playwright tests passed, including the public-mode and automated accessibility tests. All 41 backend tests passed when run alone. A concurrent first run hit Hypothesis's input-generation timing health check, and the separate rerun passed without disabling checks or modifying the application. Playwright recorded 74.8 seconds, and Edge verified that the WebM opens at 1440 × 1000. No demonstration-blocking application defects were found.
