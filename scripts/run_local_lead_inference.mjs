import { performance } from 'node:perf_hooks';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { prepare, readEvaluation } from './evaluate_lead_model.mjs';

const ALIAS = 'lead-eval-model';
const SETTINGS = {
  temperature: 0,
  seed: 42,
  max_tokens: 256,
  response_format: { type: 'json_object' },
};

async function complete(port, messages) {
  const start = performance.now();
  const response = await fetch(`http://127.0.0.1:${port}/v1/chat/completions`, {
    method: 'POST',
    redirect: 'error',
    headers: { 'Content-Type': 'application/json' },
    signal: AbortSignal.timeout(90000),
    body: JSON.stringify({ model: ALIAS, messages, ...SETTINGS }),
  });
  if (!response.ok) throw new Error(`Local inference returned HTTP ${response.status}.`);
  const data = await response.json();
  const choice = data.choices?.[0];
  if (data.model !== ALIAS || typeof choice?.message?.content !== 'string') {
    throw new Error('Local inference returned an unexpected model or response shape.');
  }
  return {
    text: choice.message.content,
    latency_ms: Math.round(performance.now() - start),
    input_tokens: data.usage?.prompt_tokens ?? null,
    output_tokens: data.usage?.completion_tokens ?? null,
    finish_reason: choice.finish_reason ?? null,
    request_id: data.id ?? null,
  };
}

function totalOrNull(a, b) {
  return Number.isSafeInteger(a) && Number.isSafeInteger(b) ? a + b : null;
}

export async function capture({ manifest, port, modelReference, weightsSha256, runtime }) {
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Provide a valid loopback port.');
  if (!modelReference?.trim() || !/^[a-f0-9]{64}$/.test(weightsSha256 ?? '') || !runtime?.trim()) {
    throw new Error('Provide the model reference, verified weights SHA-256, and runtime build.');
  }
  const responses = [];
  for (const item of manifest.cases) {
    const classification = await complete(port, item.requests.classification.messages);
    const draft = await complete(port, item.requests.draft.messages);
    responses.push({
      id: item.id,
      classification: classification.text,
      draft: draft.text,
      latency_ms: classification.latency_ms + draft.latency_ms,
      input_tokens: totalOrNull(classification.input_tokens, draft.input_tokens),
      output_tokens: totalOrNull(classification.output_tokens, draft.output_tokens),
      stages: {
        classification: { finish_reason: classification.finish_reason, request_id: classification.request_id },
        draft: { finish_reason: draft.finish_reason, request_id: draft.request_id },
      },
    });
  }
  return {
    split: manifest.split,
    workflow_sha256: manifest.workflow_sha256,
    dataset_sha256: manifest.dataset_sha256,
    kind: 'model',
    model_reference: modelReference,
    weights_sha256: weightsSha256,
    runtime,
    substitutions: { configured_models: manifest.configured_models, actual_model_alias: ALIAS },
    generation: SETTINGS,
    responses,
  };
}

async function main() {
  const { values } = parseArgs({ options: {
    split: { type: 'string' },
    port: { type: 'string', default: '8098' },
    workflow: { type: 'string' },
    cases: { type: 'string' },
    'model-reference': { type: 'string' },
    'weights-sha256': { type: 'string' },
    runtime: { type: 'string' },
  } });
  const result = await capture({
    manifest: prepare(readEvaluation({
      split: values.split, workflowFile: values.workflow, casesFile: values.cases,
    })),
    port: Number(values.port),
    modelReference: values['model-reference'],
    weightsSha256: values['weights-sha256'],
    runtime: values.runtime,
  });
  process.stdout.write(JSON.stringify(result, null, 2) + '\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(error => {
    process.stderr.write(error.message + '\n');
    process.exitCode = 1;
  });
}
