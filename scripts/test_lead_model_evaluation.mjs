import assert from 'node:assert/strict';
import { test } from 'node:test';
import { grade, prepare, readEvaluation } from './evaluate_lead_model.mjs';

const evaluation = readEvaluation({ split: 'held-out' });
const first = evaluation.cases[0];
const answer = {
  lead_type: 'purchase',
  area_preference: 'Dubai South',
  priority: 'normal',
  sentiment: 'neutral',
  recommended_sales_team: 'residential',
  budget: 1650000,
  investment_interest: true,
};
const draft = { email_reply: 'What layout do you prefer?', whatsapp_reply: 'Which layout?' };

function submission(responses, overrides = {}) {
  return {
    ...evaluation.metadata,
    kind: 'fixture',
    model_reference: 'synthetic-reference',
    responses,
    ...overrides,
  };
}

test('prepare renders both prompts and excludes expected results', () => {
  const run = prepare(evaluation);
  assert.equal(run.cases.length, 6);
  assert.equal(new Set(run.cases.map(item => item.language)).size, 2);
  assert.equal('expected' in run.cases[0], false);
  assert.ok(run.cases[0].requests.classification.messages[1].content.includes('1,650,000'));
  assert.ok(run.cases[0].requests.draft.messages[1].content.includes('1650000'));
  assert.ok(run.cases[0].requests.draft.messages[1].content.includes('then rent it'));
});

test('draft context safely preserves Arabic text, quotes, and new lines', () => {
  const phrase = 'أريد شقة "مارينا"\n{{ literal }}';
  const selected = { ...evaluation, cases: [{ ...first, input: { ...first.input, message: phrase } }] };
  const { messages } = prepare(selected).cases[0].requests.draft;
  const encoded = messages[1].content.split('Original enquiry (JSON string): ')[1];
  assert.equal(JSON.parse(encoded), phrase);
  assert.match(messages[0].content, /Match the enquiry language/);

  selected.cases[0].input.message = null;
  const empty = prepare(selected).cases[0].requests.draft.messages[1].content.split('Original enquiry (JSON string): ')[1];
  assert.equal(JSON.parse(empty), '');
});

test('separate splits have disjoint case IDs', () => {
  const development = readEvaluation({ split: 'development' });
  assert.equal(development.cases.length, 6);
  const ids = new Set(development.cases.map(item => item.id));
  assert.ok(evaluation.cases.every(item => !ids.has(item.id)));
});

test('grade uses workflow output guards and classifies incomplete coverage', () => {
  const report = grade(evaluation, submission([{ id: first.id, classification: answer, draft }]));
  assert.deepEqual([report.passed, report.failed, report.missing], [1, 0, 5]);
  assert.equal(report.model_execution_provenance, 'synthetic fixture');
  assert.equal(report.results[0].draft_review, 'pending');
});

test('malformed model output and wrong facts fail separately', () => {
  const badOutput = grade(evaluation, submission([{
    id: first.id, classification: 'not JSON', draft,
  }])).results[0];
  assert.equal(badOutput.classification_contract, false);
  assert.equal(badOutput.outcome, 'failed');
  const wrongFact = grade(evaluation, submission([{
    id: first.id, classification: { ...answer, budget: 1 }, draft,
  }])).results[0];
  assert.equal(wrongFact.classification_contract, true);
  assert.equal(wrongFact.classification_facts.find(item => item.field === 'budget').passed, false);
  assert.equal(wrongFact.outcome, 'failed');
});

test('an Arabic script signal does not complete human review', () => {
  const arabic = evaluation.cases[1];
  const report = grade(evaluation, submission([{
    id: arabic.id,
    classification: { ...answer, budget: null, investment_interest: false, area_preference: 'unknown' },
    draft: { email_reply: 'ما ميزانيتك؟', whatsapp_reply: 'ما المنطقة المفضلة؟' },
  }]));
  const detail = report.results.find(item => item.id === arabic.id);
  assert.equal(detail.arabic_script_in_both_drafts, true);
  assert.equal(detail.draft_review, 'pending');
  assert.equal(report.independent_review, 'pending');
});

test('stale fingerprints, duplicate IDs and cross-split records fail closed', () => {
  assert.throws(() => grade(evaluation, submission([], { workflow_sha256: 'stale' })), /workflow_sha256/);
  assert.throws(() => grade(evaluation, submission([], { dataset_sha256: 'stale' })), /dataset_sha256/);
  assert.throws(() => grade(evaluation, submission([{ id: first.id }, { id: first.id }])), /duplicate case IDs/);
  assert.throws(() => grade(evaluation, submission([{ id: 'dev-en-purchase' }])), /outside the selected split/);
});
