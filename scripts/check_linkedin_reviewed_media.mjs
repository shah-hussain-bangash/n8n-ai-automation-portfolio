import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const path = 'workflows/22-social-media-post-automation/workflow.json';
const workflow = JSON.parse(readFileSync(path, 'utf8'));
const node = (name) => workflow.nodes.find((entry) => entry.name === name);
const next = (name, output = 0) =>
  workflow.connections[name]?.main[output]?.map((entry) => entry.node) ?? [];
const approval = { data: { approved: true } };

function useReviewedImage(downloadedItem) {
  const calls = [];
  const result = runInNewContext(
    `(() => {${node('Use Reviewed Image').parameters.jsCode}\n})()`,
    {
      $: (name) => {
        calls.push(name);
        assert.equal(name, 'Download file');
        return { first: () => downloadedItem };
      },
      $input: { first: () => ({ json: approval }) },
    },
  );
  assert.deepEqual(calls, ['Download file']);
  return result[0];
}

test('the LinkedIn path publishes only after approval using the prior preview download', () => {
  assert.equal(workflow.active, false);
  assert.deepEqual(next('Download file'), ['Send a photo message']);
  assert.deepEqual(next('Send a photo message'), ['Send message and wait for response']);
  assert.deepEqual(next('Send message and wait for response'), ['If']);
  assert.equal(node('If').parameters.conditions.conditions[0].leftValue, '={{ $json.data?.approved === true }}');
  assert.deepEqual(next('If'), ['Use Reviewed Image']);
  assert.deepEqual(next('If', 1), []);
  assert.deepEqual(next('Use Reviewed Image'), ['Verify Reviewed Image Bytes']);
  assert.deepEqual(next('Verify Reviewed Image Bytes'), ['Acquire LinkedIn publication claim']);
  assert.deepEqual(next('Acquire LinkedIn publication claim'), ['LinkedIn publication claim acquired?']);
  assert.deepEqual(next('LinkedIn publication claim acquired?'), ['Mark row Publishing']);
  assert.deepEqual(next('LinkedIn publication claim acquired?', 1), ['LinkedIn publication claim unavailable']);
  assert.deepEqual(next('Mark row Publishing'), ['Restore reviewed image for LinkedIn']);
  assert.deepEqual(next('Restore reviewed image for LinkedIn'), ['Create a post1']);
  assert.deepEqual(next('Create a post1'), ['LinkedIn post receipt valid?']);
});

test('the published image is the same inline binary that was shown for review', () => {
  const original = { data: Buffer.from('reviewed bytes').toString('base64'), mimeType: 'image/png' };
  const result = useReviewedImage({ binary: { data: original } });
  assert.equal(result.binary.data, original);
  assert.equal(result.json, approval);
  assert.equal(result.pairedItem.item, 0);
});

test('the workflow preserves a storage-backed binary reference', () => {
  const original = { id: 'test-binary-id', mimeType: 'image/png' };
  const result = useReviewedImage({ binary: { data: original } });
  assert.equal(result.binary.data, original);
});

test('missing and empty reviewed images fail before LinkedIn can publish', () => {
  for (const item of [undefined, {}, { binary: { data: {} } }]) {
    assert.throws(() => useReviewedImage(item), /reviewed image is unavailable/);
  }
});

function verifyReviewedBytes(item, readBinary) {
  const source = node('Verify Reviewed Image Bytes').parameters.jsCode;
  const execute = runInNewContext(
    '(async function () { ' + source + '\n })',
    { $input: { all: () => [item] } },
  );
  return execute.call({
    helpers: {
      getBinaryDataBuffer: (index, property) => {
        assert.equal(index, 0);
        assert.equal(property, 'data');
        return readBinary();
      },
    },
  });
}

test('the guard reads the stored bytes and passes the original item to LinkedIn', async () => {
  const input = { binary: { data: { id: 'reviewed-image-id' } } };
  const result = await verifyReviewedBytes(input, async () => Buffer.from('reviewed bytes'));
  assert.equal(result[0], input);
});

test('unreadable and empty stored files stop before the publisher', async () => {
  await assert.rejects(verifyReviewedBytes({}, async () => {
    throw new Error('missing storage object');
  }), /reviewed image could not be read/);
  await assert.rejects(verifyReviewedBytes({}, async () => Buffer.alloc(0)), /reviewed image is empty/);
});

test('sheet writeback requires a LinkedIn share or ugcPost receipt', () => {
  const gate = 'LinkedIn post receipt valid?';
  assert.deepEqual(next(gate), ['Update row in sheet1']);
  assert.deepEqual(next(gate, 1), ['Hold row for LinkedIn reconciliation']);
  const expression = node(gate).parameters.conditions.conditions[0].leftValue.slice(3, -2);
  const evaluate = (urn) => runInNewContext(expression, { $json: { urn } });

  for (const urn of ['urn:li:share:6844785523593134080', 'urn:li:ugcPost:68447855235931240']) {
    assert.equal(evaluate(urn), true, urn);
  }
  for (const urn of [
    undefined, null, 42, '', 'urn:li:person:123', 'urn:li:image:123',
    'urn:li:share:0', 'urn:li:share:abc', 'urn:li:share:42?query=1', 'urn:li:share:42\n',
  ]) {
    assert.equal(evaluate(urn), false, JSON.stringify(urn));
  }
});

test('an uncertain publication holds only the source row outside the next scheduled batch', () => {
  const hold = 'Hold row for LinkedIn reconciliation';
  assert.equal(node('Create a post1').onError, 'continueErrorOutput');
  assert.deepEqual(next('Create a post1', 1), [hold]);
  assert.deepEqual(next(hold), ['LinkedIn receipt missing']);

  const update = node(hold).parameters;
  const successUpdate = node('Update row in sheet1').parameters;
  assert.equal(update.operation, 'update');
  assert.deepEqual(update.documentId, successUpdate.documentId);
  assert.deepEqual(update.sheetName, successUpdate.sheetName);
  assert.deepEqual(update.columns.matchingColumns, ['ID']);
  assert.deepEqual(update.columns.value, {
    ID: successUpdate.columns.value.ID,
    Status: 'Reconciliation Required',
  });
  const filter = node('Filter1').parameters.conditions.conditions[0];
  assert.equal(filter.leftValue, '={{ $json.Status }}');
  assert.equal(filter.operator.operation, 'equals');
  assert.equal(filter.rightValue, 'Pending');
  assert.notEqual(update.columns.value.Status, filter.rightValue);
});

test('writing the publishing state matches only the source row and fails closed', () => {
  const claim = node('Mark row Publishing');
  assert.equal(claim.parameters.operation, 'update');
  assert.equal(claim.onError, undefined);
  assert.equal(claim.alwaysOutputData, undefined);
  assert.deepEqual(claim.parameters.columns.matchingColumns, ['ID']);
  assert.deepEqual(claim.parameters.columns.value, {
    ID: node('Update row in sheet1').parameters.columns.value.ID,
    Status: 'Publishing',
  });
  assert.equal(node('Filter1').parameters.conditions.conditions[0].rightValue, 'Pending');
});

test('publisher input requires acknowledgement for the same row and restores only reviewed bytes', () => {
  const verified = { binary: { data: { id: 'reviewed-image' } } };
  const source = node('Restore reviewed image for LinkedIn').parameters.jsCode;
  const run = (confirmation, id = 'row-1') => runInNewContext('(function () { ' + source + '\n })()', {
    $input: { first: () => ({ json: confirmation }) },
    $: (name) => ({ first: () => {
      if (name === 'Prepare LinkedIn Post') return { json: { ID: id } };
      assert.equal(name, 'Verify Reviewed Image Bytes');
      return verified;
    } }),
  });
  const confirmation = { ID: 'row-1', Status: 'Publishing' };
  assert.equal(run(confirmation)[0].binary, verified.binary);
  assert.throws(() => run({ ...confirmation, ID: 'other-row' }), /not confirmed as Publishing/);
  assert.throws(() => run({ ...confirmation, Status: 'Pending' }), /not confirmed as Publishing/);
  assert.throws(() => run({ ...confirmation, ID: '' }, ''), /not confirmed as Publishing/);
});

test('the publication claim binds a stable row key and the gate requires a boolean acknowledgment', () => {
  const claim = node('Acquire LinkedIn publication claim');
  assert.equal(claim.type, 'n8n-nodes-base.postgres');
  assert.equal(claim.parameters.operation, 'executeQuery');
  assert.match(claim.parameters.query, /ON CONFLICT \(queue_key, source_id\) DO NOTHING/);
  assert.match(claim.parameters.query, /SELECT EXISTS \(SELECT 1 FROM claim\) AS acquired/);
  const parameters = claim.parameters.options.queryReplacement.slice(3, -2);
  const values = runInNewContext(parameters, {
    $: () => ({ first: () => ({ json: { ID: 'stable-123' } }) }),
    $execution: { id: 'run-5' },
  });
  assert.deepEqual(Array.from(values), ['REPLACE_WITH_LINKEDIN_QUEUE_KEY', 'stable-123', 'run-5']);

  const gate = node('LinkedIn publication claim acquired?');
  const expression = gate.parameters.conditions.conditions[0].leftValue.slice(3, -2);
  for (const [acquired, expected] of [[true, true], [false, false], ['true', false], [undefined, false]]) {
    assert.equal(runInNewContext(expression, { $json: { acquired } }), expected);
  }
  assert.deepEqual(next('LinkedIn publication claim unavailable'), []);
});
