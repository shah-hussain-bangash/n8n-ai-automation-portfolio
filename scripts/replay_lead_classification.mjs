import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { grade, readEvaluation } from './evaluate_lead_model.mjs';

const { values } = parseArgs({ options: {
  baseline: { type: 'string' }, workflow: { type: 'string' }, cases: { type: 'string' },
  split: { type: 'string' }, responses: { type: 'string' },
} });
if (!values.baseline || !values.responses) {
  throw new Error('Pass the archived baseline workflow and responses.');
}

const dataset = { split: values.split, casesFile: values.cases };
const baseline = readEvaluation({ ...dataset, workflowFile: values.baseline });
const candidate = readEvaluation({ ...dataset, workflowFile: values.workflow });
const validatorName = 'Validate AI Classification';
const comparable = ({ workflow }) => ({
  ...workflow,
  nodes: workflow.nodes.map(node => node.name === validatorName
    ? { ...node, parameters: { ...node.parameters, jsCode: null } }
    : node),
});
assert.deepEqual(comparable(baseline), comparable(candidate),
  'Replay comparisons allow changes only to the classification validator code.');
assert.notEqual(baseline.metadata.workflow_sha256, candidate.metadata.workflow_sha256);

const archived = JSON.parse(readFileSync(values.responses, 'utf8'));
assert.equal(archived.kind, 'model', 'Replay requires archived model output.');
const before = grade(baseline, archived);
assert.equal(before.missing, 0, 'Replay requires a complete capture.');
const after = grade(candidate, { ...archived, workflow_sha256: candidate.metadata.workflow_sha256 });

process.stdout.write(JSON.stringify({
  method: 'same_archived_model_responses',
  baseline: before,
  candidate: after,
}, null, 2) + '\n');
