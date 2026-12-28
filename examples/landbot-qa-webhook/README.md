# Landbot QA Webhook Receipt

This inactive n8n example reproduces the single-node receiver used to check the Landbot QA form. The workflow accepts a POST and acknowledges it immediately. Use it with the temporary test listener.

## Import and replay

1. Import [workflow.json](workflow.json) into an n8n test workspace. Keep it inactive.
2. Open **Webhook**, select **Test URL**, and choose **Listen for test event**.
3. In an unpublished Landbot QA agent, set the Webhook block to **POST** and enter the test URL. For a quick check, send the synthetic JSON below. To reproduce the dynamic-field test, map each key to the corresponding QA form field.
4. Open the n8n run and confirm that the body contains one item matching the synthetic input. Start a new listener before replaying it.

```json
{
  "marker": "LB-QA-PORTFOLIO-01",
  "name": "Synthetic Property Enquiry",
  "email": "qa@example.invalid",
  "phone": "+12025550146",
  "source": "landbot-qa-form"
}
```

## Recorded QA evidence

On 18 December 2026, the Landbot QA form sent the four mapped input fields to n8n Cloud. The captured phone retained its leading `+`, and replay delivered the same values. The missing-email case stopped at the form. The workflow contains just the receiver. CRM writes, deduplication, and outbound delivery were outside this run. [Case study and saved execution screenshot](https://github.com/shah-hussain-bangash/AI-Chatbot-Development-for-Real-Estate#full-contact-payload-and-replay)

## Isolated HTTP replay

GitHub Actions imported the public export into n8n 2.50.6 and temporarily activated only the single-node receiver in a disposable database. The server listened on loopback.

| Request | Observed result |
| --- | --- |
| Synthetic POST | HTTP 200. The stored n8n execution matched all submitted fields. |
| Replay of the same POST | HTTP 200. A second stored execution matched the same payload. |
| GET on the same path | HTTP 404. The POST-only receiver created no execution. |

The repository export remains inactive and credential-free. This check covered the webhook receiver without a CRM or outbound service. [GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52248910218)
