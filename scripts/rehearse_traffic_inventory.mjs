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

test('a paired child error identifies its own website without exposing provider details', () => {
  const sites = ['first', 'second', 'third'].map(Website_ID => ({ json: { Website_ID } }));
  const ok = sites.map((item, index) => ({ json: { ...item.json, ok: true }, pairedItem: { item: index } }));
  const ga4 = [ok[2], { json: { error: 'mock private provider details' }, pairedItem: { item: 1 } }, ok[0]];
  const code = name => workflow.nodes.find(node => node.name === name).parameters.jsCode;
  const joined = runInNewContext(`(() => { ${code('Combine Website Status')} })()`, {
    $runIndex: 0,
    $: name => ({ all: () => name === 'Loop Over Websites' ? sites : name === 'WF-02 GA4 Daily' ? ga4 : ok }),
  });
  assert.equal(joined[0].json.collectors_error, 0);
  assert.equal(joined[1].json.collectors_error, 1);
  assert.equal(joined[2].json.collectors_error, 0);
  assert.match(joined[1].json.details.ga4.message, /Collector execution failed/);

  const [summary] = runInNewContext(`(() => { ${code('KPI Engine')} })()`, {
    $input: { all: () => joined },
    $now: { toISO: () => '2026-12-16T08:00:00.000Z' },
  });
  assert.equal(summary.json.errors_count, 1);
  assert.equal(summary.json.alerts[0].Website_ID, 'second');
  assert.equal(summary.json.alerts[0].message, 'Collector issues: GA4');
  assert.doesNotMatch(JSON.stringify(joined), /mock private provider details/);
});

test('a mismatched result stays on its paired source and cannot replace a neighboring status', () => {
  const sites = [{ json: { Website_ID: 'source' } }, { json: { Website_ID: 'neighbor' } }];
  const healthy = sites.map((item, index) => ({
    json: { ...item.json, ok: true, status: 'Up' }, pairedItem: { item: index },
  }));
  const uptime = [
    { json: { Website_ID: 'neighbor', ok: true, status: 'Down' }, pairedItem: { item: 0 } },
    healthy[1],
    { json: { Website_ID: 'neighbor', ok: true, status: 'Down' } },
  ];
  const code = workflow.nodes.find(node => node.name === 'Combine Website Status').parameters.jsCode;
  const [source, neighbor] = runInNewContext(`(() => { ${code} })()`, {
    $runIndex: 0,
    $: name => ({ all: () => name === 'Loop Over Websites' ? sites : name === 'WF-06 Uptime' ? uptime : healthy }),
  });
  assert.equal(source.json.uptime_status, 'Unknown');
  assert.equal(source.json.details.uptime.ok, false);
  assert.match(source.json.details.uptime.message, /mismatched website ID/);
  assert.equal(neighbor.json.uptime_status, 'Up');
  assert.equal(neighbor.json.collectors_error, 0);
});
