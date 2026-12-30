// Synthetic reproduction of selected visible error classification and grouping predicates.
import assert from 'node:assert/strict';
function key(rec){return [rec.website_id||'global',rec.workflow||'wf',rec.node||'node',rec.error_type||'err'].join('|');}
function classify(rec){
 const status=rec.http_status?parseInt(rec.http_status,10):NaN;
 const msg=(rec.error_message||'').toLowerCase(),type=(rec.error_type||'').toLowerCase();
 let important=false;
 if(!Number.isNaN(status)&&status>=500)important=true;
 if(!Number.isNaN(status)&&(status===401||status===403))important=true;
 if(/ssl|certificate|ehostunreach|enotfound|econnrefused|etimedout/.test(msg))important=true;
 if(/(site|website).*(down|unavailable)|homepage.*non-200|unreachable/.test(msg))important=true;
 if(/sitewide noindex|noindex.*site|robots.*block(ing)? entire|robots.*block(ing)? whole/.test(msg))important=true;
 if(/authenticationerror|forbidden|unauthorized/.test(type))important=true;
 if(!Number.isNaN(status)&&(status===429||status===408))important=false;
 if(/rate limit|timeout|temporarily/.test(msg)&&Number.isNaN(status))important=false;
 return important?'P1':'P3';
}
const base={website_id:'fixture-site',workflow:'fixture-workflow',node:'fixture-node',error_type:'Error'};
const cases=[
 ['server_failure_p1',()=>assert.equal(classify({http_status:'503'}),'P1')],
 ['auth_failure_p1',()=>assert.equal(classify({http_status:'401'}),'P1')],
 ['rate_limit_overrides_auth_type',()=>assert.equal(classify({http_status:'429',error_type:'AuthenticationError'}),'P3')],
 ['timeout_overrides_website_unavailable_message_without_code',()=>assert.equal(classify({error_message:'website unavailable after timeout'}),'P3')],
 ['etimedout_without_literal_timeout_p1',()=>assert.equal(classify({error_message:'ETIMEDOUT'}),'P1')],
 ['nonstandard_status_parsed_as_server_failure',()=>assert.equal(classify({http_status:'503oops'}),'P1')],
 ['nonstring_message_throws',()=>assert.throws(()=>classify({error_message:{message:'synthetic'}}),TypeError)],
 ['url_and_status_not_in_grouping_key',()=>assert.equal(key({...base,url:'https://example.invalid/a',http_status:'401'}),key({...base,url:'https://example.invalid/b',http_status:'503'}))],
 ['delimiter_collision',()=>assert.equal(key({website_id:'a|b',workflow:'c',node:'d',error_type:'e'}),key({website_id:'a',workflow:'b|c',node:'d',error_type:'e'}))],
 ['missing_site_merges_global_scope',()=>assert.equal(key({...base,website_id:null}),key({...base,website_id:'global'}))],
 ['retry_count_negative_passes_numeric_check',()=>assert.equal(typeof -2==='number'?-2:0,-2)],
 ['repeated_conflict_increment_not_event_idempotent',()=>{let count=1;const conflict=n=>(n??1)+1;count=conflict(count);count=conflict(count);assert.equal(count,3)}]
];for(const [name,fn] of cases){fn();console.log('PASS '+name)}
console.log(JSON.stringify({passed:cases.length,scope:'Local synthetic reproduction only; no SQL, n8n execution or notifications'}));
