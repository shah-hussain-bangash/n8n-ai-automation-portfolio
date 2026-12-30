// Synthetic-only reproduction of selected visible source predicates and storage result.
import assert from 'node:assert/strict';
const tables=['websites','seo_runs','seo_issues','keyword_opportunities','pagespeed_results','analytics_snapshots'];
function prep(j){
 const website_id=j.website_id,run_id=j.run_id;
 if(!website_id||!run_id)return {_invalid:true,reason:'missing website_id or run_id',website_id:website_id||null,run_id:run_id||null};
 const scores=j.scores||{},cats=scores.categories||{};
 const cat=name=>{const c=cats[name]||{};return c.data_unavailable?null:c.score!=null?c.score:null;};
 const arr=x=>Array.isArray(x)?x:[];
 const seen={},issues=[];
 arr(j.issues).forEach(it=>{if(it&&it.issue_key&&!seen[it.issue_key]){seen[it.issue_key]=true;issues.push(it);}});
 return {website_id,run_id,overall_score:scores.overall!=null?scores.overall:null,score_technical:cat('technical'),issues,recommendations_json:JSON.stringify(arr(j.recommendations))};
}
function result(p){return p._invalid?{status:'skipped',reason:p.reason}:{status:'ok',tables_written:tables};}
const base={website_id:'fixture-site',run_id:'fixture-run'};
const tests=[
 ['missing_id_marks_invalid_but_returns_item',()=>assert.equal(prep({run_id:'fixture-run'})._invalid,true)],
 ['whitespace_identifier_passes_truthiness_guard',()=>assert.equal(prep({...base,website_id:' '})._invalid,undefined)],
 ['duplicate_issue_first_wins',()=>assert.deepEqual(prep({...base,issues:[{issue_key:'a',severity:'P3'},{issue_key:'a',severity:'P0'}]}).issues,[{issue_key:'a',severity:'P3'}])],
 ['prototype_named_key_skipped',()=>assert.equal(prep({...base,issues:[{issue_key:'constructor'}]}).issues.length,0)],
 ['unavailable_category_preserved_null',()=>assert.equal(prep({...base,scores:{categories:{technical:{score:100,data_unavailable:true}}}}).score_technical,null)],
 ['zero_score_preserved',()=>assert.equal(prep({...base,scores:{overall:0}}).overall_score,0)],
 ['partial_failed_writes_do_not_change_status_predicate',()=>{const simulated={websites:'ok',seo_runs:'error'};assert.equal(simulated.seo_runs,'error');assert.deepEqual(result(prep(base)),{status:'ok',tables_written:tables})}],
 ['no_write_outcomes_still_returns_all_tables',()=>assert.equal(result(prep(base)).tables_written.length,6)],
 ['invalid_skipped_only_at_terminal_predicate',()=>assert.equal(result(prep({})).status,'skipped')]
];
for(const [name,fn] of tests){fn();console.log('PASS '+name)}
console.log(JSON.stringify({passed:tests.length,scope:'Synthetic predicates only; no PostgreSQL, SQL execution or n8n runtime'}));
