const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dir=path.join(__dirname,'../examples/runtime-parser-input-boundary');
const w=JSON.parse(fs.readFileSync(path.join(dir,'workflow.json'),'utf8')),cases=JSON.parse(fs.readFileSync(path.join(dir,'cases.json'),'utf8'));
assert.equal(w.active,false);assert.deepEqual(w.nodes.map(n=>n.type),['n8n-nodes-base.manualTrigger','n8n-nodes-base.code','n8n-nodes-base.code']);assert.ok(w.nodes.every(n=>!n.credentials&&!n.disabled));
const run=new Function('$input',w.nodes[2].parameters.jsCode);
let assertions=0;const eq=(a,b)=>{assert.deepEqual(a,b);assertions++;};
for(const c of cases){
  const fixture=()=>run({all:()=>structuredClone(c.items)})[0].json;
  const out=fixture();eq(fixture(),out);
  for(const [k,v] of Object.entries(c.expected))eq(out[k],v);
  eq(out.productionValidated,false);eq(out.parserDispatchEnabled,false);eq(out.externalEffects,0);
  eq(JSON.stringify(out).includes('CANARY_PRIVATE_STRING'),false);
  if(out.status==='rejected')eq(out.accepted,[]);
  else eq(out.accepted,c.items.map(x=>({id:x.json.id,source:x.json.source,kind:'plain_text',text:x.json.text})));
}
console.log(JSON.stringify({scope:'plain-text parser input boundary fixture regression',passed:cases.length,expected:cases.length,assertions,cases:cases.map(c=>c.name),productionChanges:false},null,2));
