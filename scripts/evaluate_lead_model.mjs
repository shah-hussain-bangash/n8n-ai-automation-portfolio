import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { runInNewContext } from 'node:vm';

const root = new URL('../', import.meta.url);
const DEFAULT_WORKFLOW = new URL(
  'workflows/01-ai-real-estate-lead-management/workflow.json', root,
);
const DEFAULT_CASES = new URL('docs/evaluation/lead-model-cases.json', root);
const SPLITS = new Set(['development', 'held-out']);
const INVOCATIONS = {
  classification: 'AI Classification (OpenAI / GPT)',
  draft: 'AI Draft Response (OpenAI / GPT)',
};
const VALIDATORS = {
  classification: 'Validate AI Classification',
  draft: 'Validate AI Draft',
};

const sha256 = value => createHash('sha256').update(value).digest('hex');
const normalize = value => value.normalize('NFKC').trim().toLowerCase().replace(/\s+/gu, ' ');

function nodeByName(workflow, name) {
  const node = workflow.nodes.find(item => item.name === name);
  if (!node) throw new Error(`Workflow node is missing: ${name}`);
  return node;
}

export function readEvaluation({
  workflowFile = DEFAULT_WORKFLOW,
  casesFile = DEFAULT_CASES,
  split,
}) {
  if (!SPLITS.has(split)) throw new Error('Choose the development or held-out split.');
  const source = readFileSync(workflowFile);
  const dataset = readFileSync(casesFile);
  const workflow = JSON.parse(source);
  const datasetCases = JSON.parse(dataset).cases;
  if (new Set(datasetCases.map(item => item.id)).size !== datasetCases.length) {
    throw new Error('The dataset contains duplicate case IDs.');
  }
  const cases = datasetCases.filter(item => item.split === split);
  if (!cases.length) throw new Error('The selected split contains no cases.');
  const models = Object.fromEntries(Object.entries(INVOCATIONS).map(([key, name]) => {
    const parameters = nodeByName(workflow, name).parameters;
    return [key, parameters.modelId.value];
  }));
  return {
    workflow, cases, metadata: {
      split, workflow_sha256: sha256(source), dataset_sha256: sha256(dataset),
      configured_models: models,
    },
  };
}

function render(content, input) {
  if (!content.startsWith('=')) return content;
  const payload = String.raw`\$\("Lead Webhook \(HTTP\)"\)\.item\.json\.body\.`;
  const plain = `${payload}([a-z]+)`;
  const quotedMessage = String.raw`JSON\.stringify\(String\(${payload}message\s*\?\?\s*''\)\)`;
  const expression = new RegExp(String.raw`\{\{\s*(?:${plain}|${quotedMessage})\s*\}\}`, 'g');
  const template = content.slice(1);
  if (/\{\{|\}\}/.test(template.replace(expression, ''))) {
    throw new Error('The workflow uses an unsupported prompt expression.');
  }
  return template.replace(expression, (_, field) => {
    if (field === undefined) return JSON.stringify(String(input.message ?? ''));
    if (!Object.hasOwn(input, field)) throw new Error(`Case is missing prompt input: ${field}`);
    return input[field] === null ? '' : String(input[field]);
  });
}

export function prepare({ workflow, cases, metadata }) {
  return {
    ...metadata,
    cases: cases.map(({ id, language, input }) => ({
      id, language,
      requests: Object.fromEntries(Object.entries(INVOCATIONS).map(([key, name]) => {
        const p = nodeByName(workflow, name).parameters;
        return [key, {
          model: p.modelId.value,
          messages: p.responses.values.map(message => ({
            role: message.role ?? 'user', content: render(message.content, input),
          })),
          options: p.options,
        }];
      })),
    })),
  };
}

function validateResponse(workflow, stage, response, input) {
  if (typeof response !== 'string' && (!response || typeof response !== 'object')) return null;
  const text = typeof response === 'string' ? response : JSON.stringify(response);
  const code = nodeByName(workflow, VALIDATORS[stage]).parameters.jsCode;
  try {
    return runInNewContext(`(function () { ${code} })()`, {
      $json: { output: [{ content: [{ text }] }] },
      $: name => {
        if (name !== 'Lead Webhook (HTTP)') throw new Error('Unsupported input node.');
        return { item: { json: { body: input } } };
      },
    }, { timeout: 250 }).json;
  } catch {
    return null;
  }
}

function compareFacts(actual, expected) {
  return Object.entries(expected).map(([field, want]) => {
    const received = actual?.[field];
    const passed = Array.isArray(want)
      ? typeof received === 'string' && want.some(choice => normalize(choice) === normalize(received))
      : received === want;
    return { field, passed };
  });
}

function declaredUsage(record, name) {
  return Number.isFinite(record[name]) && record[name] >= 0 ? record[name] : null;
}

export function grade({ workflow, cases, metadata }, submission) {
  for (const key of ['split', 'workflow_sha256', 'dataset_sha256']) {
    if (submission[key] !== metadata[key]) throw new Error(`Submission ${key} differs from the prepared evaluation.`);
  }
  if (!['model', 'fixture'].includes(submission.kind)) {
    throw new Error('Submission kind must be model or fixture.');
  }
  if (typeof submission.model_reference !== 'string' || !submission.model_reference.trim()) {
    throw new Error('Provide the model reference or identify the fixture.');
  }
  if (!Array.isArray(submission.responses)) throw new Error('Submission responses must be an array.');
  const responses = new Map(submission.responses.map(record => [record.id, record]));
  if (responses.size !== submission.responses.length) throw new Error('Submission contains duplicate case IDs.');
  if ([...responses.keys()].some(id => !cases.some(item => item.id === id))) {
    throw new Error('Submission includes a case outside the selected split.');
  }
  const results = cases.map(item => {
    const record = responses.get(item.id);
    if (!record) return { id: item.id, language: item.language, outcome: 'missing' };
    const classification = validateResponse(workflow, 'classification', record.classification, item.input);
    const draft = validateResponse(workflow, 'draft', record.draft, item.input);
    const facts = compareFacts(classification?.classification, item.expected);
    return {
      id: item.id, language: item.language,
      outcome: classification && draft && facts.every(fact => fact.passed) ? 'passed' : 'failed',
      classification_contract: Boolean(classification),
      ...(classification?.classificationSources ? { classification_sources: classification.classificationSources } : {}),
      draft_contract: Boolean(draft),
      ...(draft?.draftSource ? { draft_source: draft.draftSource } : {}),
      classification_facts: facts,
      draft_review: 'pending',
      ...(draft && item.language === 'ar' ? {
        arabic_script_in_both_drafts: /\p{Script=Arabic}/u.test(draft.emailText)
          && /\p{Script=Arabic}/u.test(draft.whatsappText),
      } : {}),
      latency_ms: declaredUsage(record, 'latency_ms'),
      input_tokens: declaredUsage(record, 'input_tokens'),
      output_tokens: declaredUsage(record, 'output_tokens'),
    };
  });
  const count = outcome => results.filter(result => result.outcome === outcome).length;
  return {
    ...metadata,
    evidence_kind: submission.kind,
    model_reference: submission.model_reference,
    model_execution_provenance: submission.kind === 'fixture' ? 'synthetic fixture' : 'supplied by operator',
    cases: results.length,
    passed: count('passed'),
    failed: count('failed'),
    missing: count('missing'),
    independent_review: 'pending',
    results,
  };
}

function main() {
  const { values } = parseArgs({
    options: {
      split: { type: 'string' },
      workflow: { type: 'string' },
      cases: { type: 'string' },
      responses: { type: 'string' },
    },
  });
  const evaluation = readEvaluation({
    split: values.split, workflowFile: values.workflow, casesFile: values.cases,
  });
  const result = values.responses
    ? grade(evaluation, JSON.parse(readFileSync(values.responses, 'utf8')))
    : prepare(evaluation);
  process.stdout.write(JSON.stringify(result, null, 2) + '\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    main();
  } catch (error) {
    process.stderr.write(error.message + '\n');
    process.exitCode = 1;
  }
}
