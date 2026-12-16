# Lead classification and draft evaluation

This evaluation uses the real estate lead export's two model prompts and its JavaScript output guards. It helps a reviewer separate response shape, classification accuracy, and draft quality.

## Dataset

The [case set](lead-model-cases.json) contains 12 synthetic enquiries. The development and held-out splits each have three English and three Arabic cases. They cover buying, renting, investment intent, incomplete and conflicting budgets, a missing area and an unsupported request. Keep held-out expectations fixed after the development pass. Record testing done with access to these labels as a public-fixture evaluation.

## Run an evaluation

1. Generate the development request manifest from the repository root with Node 24.

   ```bash
   node scripts/evaluate_lead_model.mjs --split development > lead-requests.json
   ```

2. Run each prepared classification and draft request independently in the approved model-only test account. Record the actual model revision and keep a private request log. The manifest includes the configured model, message roles and response options from the workflow. The renderer supports the export's webhook field expressions and renders a null case field as blank.
3. Create a response file with the original split and hashes from the request manifest. Include one record per case. Store raw output text as a string or provide the parsed JSON object. The optional latency and token totals belong to both model calls for that case.

   ```json
   {
     "kind": "model",
     "model_reference": "replace-with-observed-model-revision",
     "split": "development",
     "workflow_sha256": "copy-from-request-manifest",
     "dataset_sha256": "copy-from-request-manifest",
     "responses": [
       {
         "id": "dev-en-purchase",
         "classification": "<raw JSON text from classification>",
         "draft": "<raw JSON text from drafting>"
       }
     ]
   }
   ```

4. Score the outputs. Prepare and run the held-out split after freezing the prompts and model configuration.

   ```bash
   node scripts/evaluate_lead_model.mjs --split development --responses lead-responses.json > lead-report.json
   node scripts/evaluate_lead_model.mjs --split held-out > held-out-requests.json
   ```

## Interpret the report

- **Contract checks** run the exported n8n JavaScript validators on the supplied responses. Invalid JSON and missing required fields fail the corresponding contract.
- **Fact checks** compare the expected fields per case. Budget and investment intent use typed equality. Area and lead type use the documented accepted labels after case and whitespace normalization.
- **Draft review** requires a reviewer to assess clarity, language, supported claims, and the case-specific rubric. The Arabic-script signal indicates script presence in both drafts. Report draft quality separately after review.
- **Coverage** counts missing responses explicitly. Model evidence records the operator's reported model identity. Retain associated provider receipts or execution IDs in a restricted record if an independent reviewer needs to confirm the run.
- **Usage** records supplied latency and token counts. Report actual provider cost separately when available.

Both prompts receive the original enquiry. The drafting prompt serializes the enquiry as a JSON string and asks for a reply in the enquiry language. Missing enquiry text is rendered as an empty string for drafting. Review the supported facts, language and handling of requests for unverified commitments in the actual model responses.

## Verify the evaluator

```bash
node --test scripts/test_lead_model_evaluation.mjs
node scripts/evaluate_lead_model.mjs --split held-out --responses docs/evaluation/evaluator-fixture-responses.json
```

The [recorded fixture sample](evaluator-fixture-report.json) shows one passing case, one failing case and four missing cases. Its values came from synthetic responses. Connected model evaluation and independent draft review remain pending.
