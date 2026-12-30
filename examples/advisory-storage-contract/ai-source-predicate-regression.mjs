// Synthetic-only reproduction of selected visible AI wrapper and payload predicates.
// No model calls, credentials, network or actual audit data.
import assert from 'node:assert/strict';
function observedWrap(resp){
 let ai=null;
 try{const out=resp.output;if(Array.isArray(out)&&out[0]&&Array.isArray(out[0].content)&&out[0].content[0]){const t=out[0].content[0].text;ai=typeof t==='object'?t:typeof t==='string'?JSON.parse(t):null;}}catch{ai=null;}
 return ai?{status:'ok',ai}:{status:'ai_unavailable',raw:resp.output||null};
}
const envelope=text=>({output:[{content:[{text}]}]});
const cap=(arr,n)=>Array.isArray(arr)?arr.slice(0,n):[];
const keys=['critical_findings','high_priority_findings','medium_priority_findings','low_priority_findings','quick_wins','content_opportunities','technical_recommendations','onpage_recommendations','performance_recommendations','keyword_opportunities','recommended_next_actions'];
const valid={summary:'Synthetic review',...Object.fromEntries(keys.map(k=>[k,[]]))};
const cases=[
 ['expected_envelope_object',()=>assert.equal(observedWrap(envelope(valid)).status,'ok')],
 ['expected_envelope_json_text',()=>assert.equal(observedWrap(envelope(JSON.stringify(valid))).status,'ok')],
 ['empty_object_accepted',()=>assert.equal(observedWrap(envelope({})).status,'ok')],
 ['array_accepted',()=>assert.equal(observedWrap(envelope([])).status,'ok')],
 ['json_string_scalar_accepted',()=>assert.equal(observedWrap(envelope('"not a schema"')).status,'ok')],
 ['invalid_priority_confidence_and_unreferenced_url_accepted',()=>assert.equal(observedWrap(envelope({...valid,critical_findings:[{priority:'P9',confidence:2,affected_url:'https://unrelated.invalid/',evidence:'not in input'}]})).status,'ok')],
 ['invalid_json_returns_unavailable_and_raw',()=>{const r=observedWrap(envelope('not json'));assert.equal(r.status,'ai_unavailable');assert.ok(r.raw)}],
 ['alternate_shape_returns_unavailable',()=>assert.equal(observedWrap({text:JSON.stringify(valid)}).status,'ai_unavailable')],
 ['array_cap_limits_count',()=>assert.equal(cap(Array.from({length:40},()=>({})),25).length,25)],
 ['array_cap_does_not_limit_item_length_or_fields',()=>{const item={evidence:'x'.repeat(50000),raw_html:'<p>synthetic</p>'};const bounded=cap([item],25);assert.equal(bounded[0].evidence.length,50000);assert.equal(bounded[0].raw_html,item.raw_html)}],
 ['array_cap_preserves_input_order_not_priority',()=>assert.equal(cap([{priority:'P4'},{priority:'P0'}],1)[0].priority,'P4')]
];
for(const [name,fn] of cases){fn();console.log('PASS '+name)}
console.log(JSON.stringify({passed:cases.length,scope:'Synthetic reproduction of selected predicates only; no model or n8n execution'}));
