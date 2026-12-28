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

The public import uses an example webhook path and was checked for JSON structure and credential-free, inactive state.
