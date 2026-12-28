import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const path = '../examples/dpd-organic-social/ga4-pinterest-draft-measurement.json';
const workflow = JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const nodes = Object.fromEntries(workflow.nodes.map(node => [node.name, node]));
const schedule = 'Phase 27 daily schedule';
const guard = 'Phase 27 approved dates only';
const manual = 'Manual launch reconciliation';
const build = 'Build launch window';
const report = 'Read-only GA4 social report';
const reconcile = 'Reconcile scheduled campaign IDs';

assert.equal(workflow.active, false);
assert.ok(workflow.nodes.every(node => !node.credentials));
assert.equal(workflow.settings.timezone, 'Asia/Dubai');
assert.equal(nodes[schedule].type, 'n8n-nodes-base.scheduleTrigger');
assert.deepEqual(nodes[schedule].parameters.rule.interval.map(rule => rule.expression), [
  '0 10 28-31 12 *',
  '0 10 1-4 1 *',
]);
assert.deepEqual(Object.entries(workflow.connections).map(([name, connection]) => [
  name, connection.main.flat().map(edge => edge.node),
]).sort(), [
  [schedule, [guard]],
  [guard, [build]],
  [manual, [build]],
  [build, [report]],
  [report, [reconcile]],
].sort());
assert.equal(nodes[report].parameters.method, 'POST');
assert.match(nodes[report].parameters.url, /analyticsdata\.googleapis\.com\/.*:runReport/);

function execute(name, globals) {
  assert.equal(nodes[name].type, 'n8n-nodes-base.code');
  const output = runInNewContext(
    '(function () {\n' + nodes[name].parameters.jsCode + '\n})()',
    globals,
    { timeout: 1000 },
  );
  return JSON.parse(JSON.stringify(output));
}

function runGuard(instant, mode = 'production') {
  return execute(guard, {
    Date: class extends Date {
      constructor() {
        super(instant);
      }
    },
    $execution: { mode },
  });
}

const approvedDates = [
  '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31',
  '2027-01-01', '2027-01-02', '2027-01-03', '2027-01-04',
];

for (const date of approvedDates) {
  assert.deepEqual(runGuard(date + 'T06:00:00Z'), [{
    json: { scheduledDate: date, scheduledTime: '10:00', timezone: 'Asia/Dubai' },
  }]);
}

const blockedTimes = [
  ['2026-12-27T06:00:00Z'],
  ['2027-01-05T06:00:00Z'],
  ['2027-12-28T06:00:00Z'],
  ['2026-12-28T05:59:00Z'],
  ['2026-12-28T06:01:00Z'],
  ['2026-12-28T06:00:00Z', 'manual'],
];

for (const [instant, mode] of blockedTimes) {
  assert.deepEqual(runGuard(instant, mode), [], instant + ' ' + (mode ?? 'production'));
}

const landing = '/complete-list-of-developers-in-dubai/';
const id = 'pin-w1-developer-checklist-r1';
const matchingRows = [
  ['20261226', id, landing, ['2', '1', '0']],
  ['20261227', id, landing, ['3', '2', '1']],
  ['20261228', id, '/wrong-destination/', ['4', '3', '0']],
  ['20261229', 'unknown-id', landing, ['5', '2', '0']],
].map(([date, contentId, page, metrics]) => ({
  dimensionValues: [date, 'pinterest', contentId, page].map(value => ({ value })),
  metricValues: metrics.map(value => ({ value })),
}));

function runReconciliation(rows, overrides = {}) {
  const response = {
    dimensionHeaders: ['date', 'sessionManualSource', 'sessionManualAdContent', 'landingPage'].map(name => ({ name })),
    metricHeaders: ['sessions', 'engagedSessions', 'keyEvents'].map(name => ({ name })),
    metadata: { timeZone: 'Asia/Dubai' },
    rows,
    rowCount: rows.length,
    ...overrides,
  };
  return execute(reconcile, {
    $: name => {
      assert.equal(name, build);
      return { first: () => ({ json: { start: '2026-12-17', end: '2026-12-29' } }) };
    },
    $input: { first: () => ({ json: response }) },
  })[0].json;
}

const result = runReconciliation(matchingRows);
assert.equal(result.posts.length, 5);
assert.equal(result.status, 'review_required');
assert.deepEqual(result.total, { sessions: 14, engagedSessions: 8, keyEvents: 1 });
assert.equal(result.posts[0].id, id);
assert.equal(result.posts[0].preSchedule.sessions, 2);
assert.equal(result.posts[0].scheduledDay.sessions, 3);
assert.equal(result.posts[0].afterScheduledDay.sessions, 4);
assert.equal(result.posts[0].landingMismatch.sessions, 4);
assert.equal(result.unmatched.sessions, 5);
assert.equal(runReconciliation([]).status, 'no_report_rows');
assert.throws(() => runReconciliation(matchingRows, { rowCount: 5 }), /Incomplete report/);
assert.throws(() => runReconciliation([matchingRows[0], matchingRows[0]]), /duplicate report row/);
assert.throws(() => runReconciliation([], { metadata: { timeZone: 'UTC' } }), /Unexpected property timezone/);

console.log(JSON.stringify({
  scope: 'Public export wiring and Code node execution with a fixed clock and synthetic GA4 rows',
  schedule: { approved_dates_passed: approvedDates.length, rejected_cases_passed: blockedTimes.length },
  reconciliation: { cases_passed: 5, synthetic_rows_in_attribution_case: matchingRows.length },
}, null, 2));
