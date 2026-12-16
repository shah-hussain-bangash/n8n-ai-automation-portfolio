import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const workflow = JSON.parse(readFileSync(new URL(
  '../workflows/19-master-traffic-orchestrator/workflow.json', import.meta.url,
), 'utf8'));
const guard = 'Validate Active Website IDs';
const validation = workflow.nodes.find(node => node.name === guard);

function validate(rows) {
  const items = rows.map(row => ({ json: row }));
  return runInNewContext(`(function () { ${validation.parameters.jsCode} })()`, {
    $input: { all: () => items },
  });
}

function targets(name, output = 0) {
  return workflow.connections[name].main[output].map(edge => edge.node);
}

test('active inventory is validated before batches and empty inventory still reports', () => {
  assert.equal(workflow.active, false);
  assert.deepEqual(targets('Any Active Websites?', 0), [guard]);
  assert.deepEqual(targets('Any Active Websites?', 1), ['KPI Engine']);
  assert.deepEqual(targets(guard), ['Loop Over Websites']);
});

test('unique rows spanning multiple batches continue unchanged', () => {
  const rows = Array.from({ length: 11 }, (_, i) => ({ Website_ID: i, Domain: 'example.invalid' }));
  assert.deepEqual(validate(rows).map(item => item.json), rows);
});

test('duplicate IDs across batch boundaries are rejected', () => {
  const rows = Array.from({ length: 10 }, (_, i) => ({ Website_ID: i }));
  rows.push({ Website_ID: ' 0 ' });
  assert.throws(() => validate(rows), /duplicate Website_ID/);
});

test('empty and invalid IDs are rejected', () => {
  for (const Website_ID of [null, ' ', {}, true]) {
    assert.throws(() => validate([{ Website_ID }]), /missing or invalid Website_ID/);
  }
});
