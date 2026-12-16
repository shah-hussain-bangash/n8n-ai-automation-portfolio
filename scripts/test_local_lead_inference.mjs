import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { test } from 'node:test';
import { capture } from './run_local_lead_inference.mjs';

const messages = [{ role: 'user', content: 'استفسار تجريبي' }];
const manifest = {
  split: 'held-out', workflow_sha256: 'export', dataset_sha256: 'dataset',
  configured_models: { classification: 'gpt-4o', draft: 'gpt-4o' },
  cases: [{ id: 'fixture-id', requests: { classification: { messages }, draft: { messages } } }],
};
const metadata = { manifest, modelReference: 'model-file', runtime: 'fixture', weightsSha256: 'a'.repeat(64) };

test('capture sends two requests to loopback and records original model output and usage', async t => {
  const requests = [];
  const server = createServer(async (req, res) => {
    let body = '';
    for await (const chunk of req) body += chunk;
    requests.push({ url: req.url, body: JSON.parse(body) });
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      id: 'fixture-request', model: 'lead-eval-model',
      choices: [{ message: { content: '{"untouched":"مرحباً"}' }, finish_reason: 'stop' }],
      usage: { prompt_tokens: 10, completion_tokens: 7 },
    }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const result = await capture({ ...metadata, port: server.address().port });
  assert.equal(requests.length, 2);
  assert.ok(requests.every(item => item.url === '/v1/chat/completions'));
  assert.deepEqual(requests[1].body.messages, messages);
  assert.equal(requests[1].body.response_format.type, 'json_object');
  assert.equal(requests[1].body.temperature, 0);
  assert.equal(result.kind, 'model');
  assert.equal(result.responses[0].classification, '{"untouched":"مرحباً"}');
  assert.equal(result.responses[0].input_tokens, 20);
  assert.equal(result.responses[0].output_tokens, 14);
  assert.equal(result.responses[0].stages.draft.finish_reason, 'stop');
});

test('capture refuses a missing runtime fingerprint before starting inference', async () => {
  await assert.rejects(capture({ ...metadata, port: 8098, weightsSha256: 'unverified' }), /weights SHA-256/);
});
