const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const root=path.join(__dirname,"..","examples/runtime-incident-monitoring");
const workflow=JSON.parse(fs.readFileSync(path.join(root,"workflow.json"),"utf8"));
const cases=JSON.parse(fs.readFileSync(path.join(root,"cases.json"),"utf8"));
assert.equal(workflow.active,false);
assert.deepEqual(workflow.nodes.map(n=>n.type),["n8n-nodes-base.manualTrigger","n8n-nodes-base.code","n8n-nodes-base.code"]);
assert(workflow.nodes.every(n=>!n.credentials));
const reduce=new Function("$input",workflow.nodes[2].parameters.jsCode);
const results=[];
for(const c of cases){
  const r=reduce({first:()=>({json:c.input})})[0].json;
  for(const [p,v] of Object.entries(c.expected))assert.deepEqual(p.split(".").reduce((o,k)=>o[k],r),v,c.name+":"+p);
  assert.equal(r.notificationEnabled,false,c.name);
  assert.equal(r.productionValidated,false,c.name);
  assert(!JSON.stringify(r).includes("CANARY_PRIVATE_STRING"),c.name);
  if(r.status==="fixture_evaluated"){
    assert(r.alerts.every(a=>a.delivery==="suppressed_fixture"),c.name);
    assert(r.auditEvents.every(e=>Object.keys(e).sort().join(",")==="at,id,service,signal,status"),c.name);
  }else assert.equal(r.checkpoint,undefined,c.name);
  results.push(c.name);
}
console.log(JSON.stringify({scope:"local synthetic Code-node regression",passed:results.length,expected:cases.length,cases:results,production_changes:false},null,2));
