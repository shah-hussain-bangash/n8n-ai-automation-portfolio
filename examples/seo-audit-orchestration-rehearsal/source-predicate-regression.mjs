// Synthetic-only reproduction of selected observed source predicates, not a workflow export.
import assert from "node:assert/strict";
const truthy=v=>v===true||v==="TRUE"||v==="true"||v===1||v==="1"||v==="yes";
function validUrl(u){try{const p=new URL(u);return !!p.hostname&&p.hostname.indexOf(".")>-1;}catch{return false;}}
function selection(rows,testMode){const active=rows.filter(r=>truthy(r.active));const valid=active.filter(r=>r.valid);const invalid=active.filter(r=>!r.valid);return {planned:active.length,selectedValid:testMode?valid.slice(0,2):valid,invalid};}
const rows=[...Array.from({length:4},(_,i)=>({id:"valid-"+i,active:true,valid:true})),...Array.from({length:3},(_,i)=>({id:"invalid-"+i,active:true,valid:false})),{id:"disabled",active:false,valid:true}];
const tests=[
["test_cap_limits_valid_rows_only",()=>{const s=selection(rows,true);assert.equal(s.selectedValid.length,2);assert.equal(s.invalid.length,3);assert.equal(s.planned,7)}],
["full_mode_selects_all_valid",()=>{const s=selection(rows,false);assert.equal(s.selectedValid.length,4)}],
["duplicate_ids_not_deduplicated_by_selection",()=>assert.equal(selection([{id:"same",active:true,valid:true},{id:"same",active:true,valid:true}],true).selectedValid.length,2)],
["ftp_scheme_passes_observed_predicate",()=>assert.equal(validUrl("ftp://example.invalid/file"),true)],
["https_scheme_passes_observed_predicate",()=>assert.equal(validUrl("https://example.invalid/"),true)],
["numeric_property_trim_throws",()=>assert.throws(()=>((123||"").trim()),TypeError)],
["utc_date_differs_at_dubai_midnight",()=>assert.equal(new Date("2026-12-30T01:00:00+04:00").toISOString().slice(0,10),"2026-12-29")]
];
for(const [name,fn] of tests) {fn();console.log("PASS "+name)}
console.log(JSON.stringify({passed:tests.length,scope:"Selected source predicates on synthetic rows only; no n8n or provider execution"}));
