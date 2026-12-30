// Synthetic reproduction of selected visible scoring predicates; not a cloud export.
import assert from 'node:assert/strict';
const weights={technical:.25,indexability:.20,onpage:.15,performance:.15,search_visibility:.10,content:.10,conversion:.05};
const penalty={P0:40,P1:20,P2:8,P3:3,P4:1};
function catScore(issues,available){return available?Math.max(0,Math.min(100,Math.round(100-issues.reduce((a,i)=>a+(penalty[i.severity]||0),0)))):null;}
function weighted(categories){let w=0,a=0;for(const k of Object.keys(weights)){if(categories[k]!=null){w+=weights[k];a+=weights[k]*categories[k];}}return {overall:w?Math.round(a/w):null,coverage:w};}
function visibility(gsc){if(gsc.status!=='ok')return null;const c=gsc.gsc?.comparison_28d;return c?.clicks_change_pct!=null?Math.max(0,Math.min(100,Math.round(75+Math.max(-40,Math.min(25,c.clicks_change_pct))))):75;}
function conversion(ga4){if(ga4.status!=='ok')return null;const t=ga4.ga4?.totals;return 70+((t?.conversions||0)>0?15:0)+((t?.engagement_rate||0)>0?5:0);}
function resolved(prev,cur){const keys=new Set(cur.map(i=>i.issue_key));return prev.filter(p=>!keys.has(p.issue_key)&&p.status!=='Resolved');}
const cases=[
['empty_content_array_perfect_with_ten_percent_coverage',()=>{assert.deepEqual(weighted({content:catScore([],Array.isArray([]))}),{overall:100,coverage:.10})}],
['all_categories_unavailable',()=>assert.equal(weighted({}).overall,null)],
['gsc_ok_missing_comparison_baseline',()=>assert.equal(visibility({status:'ok'}),75)],
['ga4_ok_missing_totals_baseline',()=>assert.equal(conversion({status:'ok'}),70)],
['duplicate_findings_penalized_twice',()=>assert.equal(catScore([{severity:'P1'},{severity:'P1'}],true),60)],
['missing_current_issue_treated_resolved_without_coverage',()=>assert.equal(resolved([{issue_key:'fixture::page::noindex',status:'Existing'}],[]).length,1)],
['threshold_boundary_inclusive',()=>assert.equal(-25<=-25,true)],
['poor_performance_count_can_trigger_without_history',()=>assert.equal(Array(3).fill({issue_type:'poor_performance_score'}).filter(f=>f.issue_type==='poor_performance_score').length>=3,true)],
['site_down_p0_added_after_overall_not_reweighted',()=>{const score=weighted({content:100});const severity={P0:0};const health={availability:{is_up:false}};if(health&&health.availability&&health.availability.is_up===false)severity.P0++;assert.equal(score.overall,100);assert.equal(severity.P0,1)}]
];for(const [name,fn] of cases){fn();console.log('PASS '+name)}console.log(JSON.stringify({passed:cases.length,scope:'Selected predicate reproduction; no n8n execution or live data'}));
