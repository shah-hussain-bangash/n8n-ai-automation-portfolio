import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const workflow = JSON.parse(readFileSync(new URL(
  '../workflows/01-ai-real-estate-lead-management/workflow.json', import.meta.url,
), 'utf8'));
const nodes = new Map(workflow.nodes.map(node => [node.name, node]));
const classification = 'Validate AI Classification';
const draft = 'Validate AI Draft';
const valid = {
  lead_type: 'purchase', budget: 1000000, investment_interest: false,
  area_preference: 'Dubai', priority: 'normal', sentiment: 'neutral',
  recommended_sales_team: 'residential',
};

function run(name, text, message = '') {
  const $json = { output: [{ content: [{ text }] }] };
  const $ = node => {
    assert.equal(node, 'Lead Webhook (HTTP)');
    return { item: { json: { body: { message } } } };
  };
  return runInNewContext(`(function () { ${nodes.get(name).parameters.jsCode} })()`, { $json, $ }).json;
}

function target(name) {
  return workflow.connections[name].main[0][0].node;
}

test('both model outputs are validated before downstream actions', () => {
  assert.equal(workflow.active, false);
  assert.equal(target('AI Classification (OpenAI / GPT)'), classification);
  assert.equal(target(classification), 'Save AI Data to Odoo Lead');
  assert.equal(target('AI Draft Response (OpenAI / GPT)'), draft);
  assert.equal(target(draft), 'Format Email (HTML/Text)');
});

test('valid classifications preserve typed values and explicit unknowns', () => {
  assert.equal(run(classification, JSON.stringify(valid)).classification.budget, 1000000);
  const unknown = run(classification, JSON.stringify({ ...valid, budget: null, investment_interest: null }));
  assert.equal(unknown.classification.budget, null);
  assert.equal(unknown.classification.investment_interest, null);
});

test('invalid classification output is rejected before CRM classification writeback', () => {
  for (const input of ['bad JSON', '{}', JSON.stringify({ ...valid, budget: 'unknown' }),
    JSON.stringify({ ...valid, investment_interest: 'false' }), JSON.stringify({ ...valid, priority: ' ' })]) {
    assert.throws(() => run(classification, input), /Invalid lead classification output/);
  }
});

test('a bilingual plain-text draft retains text and escapes email markup', () => {
  const output = run(draft, JSON.stringify({
    email_reply: 'Hello <a href="example.invalid"> & مرحباً',
    whatsapp_reply: 'مرحباً',
  }));
  assert.equal(output.emailText, 'Hello &lt;a href=&quot;example.invalid&quot;&gt; &amp; مرحباً');
  assert.equal(output.whatsappText, 'مرحباً');
});

test('missing or empty draft channels are rejected before approval', () => {
  for (const value of [{}, { email_reply: 'ok' }, { email_reply: ' ', whatsapp_reply: 'ok' }]) {
    assert.throws(() => run(draft, JSON.stringify(value)), /Invalid lead draft output/);
  }
});

test('an Arabic enquiry uses a fixed Arabic draft for invalid or mismatched model output', () => {
  const enquiry = 'أبحث عن شقة في Dubai South. هل تم الحجز؟';
  for (const input of [
    '{"email_reply": "أهلاً',
    JSON.stringify({ email_reply: 'شكراً', whatsapp_reply: 'Hello! أ' }),
    JSON.stringify({ email_reply: 'Thank you', whatsapp_reply: 'Hello' }),
  ]) {
    const output = run(draft, input, enquiry);
    assert.equal(output.draftSource, 'arabic_template');
    assert.equal(output.emailText, 'شكراً لتواصلك معنا. يمكن لفريقنا مراجعة استفسارك ومساعدتك في الخطوة التالية.');
    assert.equal(output.whatsappText, 'أهلاً بك. يمكن لفريقنا مراجعة استفسارك.');
  }
});

test('Arabic drafts with Latin property names retain the model text when both channels match', () => {
  const email_reply = 'شكراً لسؤالك. يمكننا مراجعة طلبك في Dubai South.';
  const whatsapp_reply = 'يمكننا مساعدتك في مراجعة طلبك.';
  const output = run(draft, JSON.stringify({ email_reply, whatsapp_reply }), 'أريد شقة في دبي');
  assert.equal(output.emailText, email_reply);
  assert.equal(output.whatsappText, whatsapp_reply);
  assert.equal(output.draftSource, undefined);
});
