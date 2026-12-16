import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const workflow = JSON.parse(readFileSync(new URL(
  '../workflows/22-social-media-post-automation/workflow.json', import.meta.url,
), 'utf8'));
const nodes = new Map(workflow.nodes.map(node => [node.name, node]));

function targets(name, output = 0) {
  return workflow.connections[name]?.main[output]?.map(edge => edge.node) ?? [];
}

function evaluateCondition(name, item) {
  const expression = nodes.get(name).parameters.conditions.conditions[0].leftValue;
  assert.match(expression, /^=\{\{.*\}\}$/s);
  return runInNewContext(expression.slice(3, -2), { $json: item });
}

function restoreReviewedImage(preview) {
  const code = nodes.get('Restore Reviewed Image').parameters.jsCode;
  return runInNewContext(`(function () { ${code} })()`, {
    $: name => {
      assert.equal(name, 'Download file');
      return { first: () => preview };
    },
    $input: { first: () => ({ json: { data: { approved: true } } }) },
  })[0];
}

test('the same loaded image goes to preview and publisher, with approval in between', () => {
  assert.equal(workflow.active, false);
  assert.deepEqual(targets('Download file'), ['Send a photo message']);
  assert.equal(nodes.get('Send a photo message').parameters.binaryData, true);
  assert.deepEqual(targets('Send a photo message'), ['Send message and wait for response']);
  assert.deepEqual(targets('Send message and wait for response'), ['If']);
  assert.deepEqual(targets('If', 0), ['Restore Reviewed Image']);
  assert.deepEqual(targets('If', 1), []);
  assert.deepEqual(targets('Restore Reviewed Image'), ['Create a post1']);
  assert.equal(nodes.get('Restore Reviewed Image').type, 'n8n-nodes-base.code');
  const approvedDraft = "$('Prepare LinkedIn Post').first().json.GeneratedPost";
  assert.ok(nodes.get('Send message and wait for response').parameters.message.includes(approvedDraft));
  assert.ok(nodes.get('Create a post1').parameters.text.includes(approvedDraft));
});

test('approval requires an explicit boolean true', () => {
  assert.equal(evaluateCondition('If', { data: { approved: true } }), true);
  for (const item of [{}, { data: { approved: false } }, { data: { approved: 'true' } }]) {
    assert.equal(evaluateCondition('If', item), false);
  }
});

test('the post receives the preview binary, including a persisted storage reference', () => {
  for (const reviewed of [
    { data: 'cHJldmlldy1pbWFnZQ==', mimeType: 'image/png' },
    { data: 'filesystem-v2', id: 'filesystem-v2:test-preview', mimeType: 'image/png' },
  ]) {
    const postInput = restoreReviewedImage({ binary: { data: reviewed } });
    assert.equal(postInput.binary.data, reviewed);
  }
});

test('missing or unusable preview media stops before publication', () => {
  for (const preview of [{}, { binary: { data: { data: '' } } }, { binary: { data: {} } }]) {
    assert.throws(() => restoreReviewedImage(preview), /reviewed image is unavailable/i);
  }
});

test('only a successful LinkedIn post reference permits Posted status', () => {
  const guard = 'LinkedIn post receipt valid?';
  assert.deepEqual(targets('Create a post1'), [guard]);
  assert.deepEqual(targets(guard, 0), ['Update row in sheet1']);
  assert.deepEqual(targets(guard, 1), ['LinkedIn receipt missing']);
  assert.equal(nodes.get('Update row in sheet1').parameters.columns.value.Status, 'Posted');
  for (const urn of ['urn:li:share:123', 'urn:li:ugcPost:456']) {
    assert.equal(evaluateCondition(guard, { urn }), true);
  }
  for (const item of [{}, { urn: 'urn:li:person:123' }, { urn: 'urn:li:share:bad' },
    { urn: 'urn:li:share:123', error: 'uncertain response' }]) {
    assert.equal(evaluateCondition(guard, item), false);
  }
});
