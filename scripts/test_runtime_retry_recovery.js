const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const dir=path.join(__dirname,"..","examples/runtime-retry-recovery");
const workflow=JSON.parse(fs.readFileSync(path.join(dir,"workflow.json"),"utf8")),cases=JSON.parse(fs.readFileSync(path.join(dir,"cases.json"),"utf8"));
assert.equal(workflow.active,false);assert.deepEqual(workflow.nodes.map(n=>n.type),["n8n-nodes-base.manualTrigger","n8n-nodes-base.code","n8n-nodes-base.code"]);assert(workflow.nodes.every(n=>!n.credentials));
assert(workflow.nodes.filter(n=>n.type==="n8n-nodes-base.code").every(n=>n.parameters.language==="javaScript"));
const execute=new Function("$input",workflow.nodes[2].parameters.jsCode);
const names=[];let assertions=0;
function eq(a,b,label){assert.deepEqual(a,b,label);assertions++;}
for(const c of cases){
  const run=()=>execute({first:()=>({json:structuredClone(c.input)})})[0].json;
  const result=run();eq(run(),result,c.name+": deterministic replay");
  for(const [p,v] of Object.entries(c.expected))eq(p.split(".").reduce((o,k)=>o?.[k],result),v,c.name+":"+p);
  eq(result.productionValidated,false,c.name);eq(result.dispatchEnabled,false,c.name);eq(result.externalEffects,0,c.name);
  eq(JSON.stringify(result).includes("CANARY_PRIVATE_STRING"),false,c.name);
  if(result.status==="fixture_evaluated"){
    eq(Object.values(result.counts).reduce((a,b)=>a+b,0),result.jobs.length,c.name+": count reconciliation");
    eq(new Set(result.jobs.map(j=>j.jobId)).size,result.jobs.length,c.name+": unique jobs");
    eq(result.jobs.every(j=>j.attempt<=3&&j.recoveries<=1),true,c.name+": bounds");
    eq(result.jobs.every(j=>j.state==="leased"?(j.leaseId!==null&&j.leaseUntil!==null):(j.leaseId===null&&j.leaseUntil===null)),true,c.name+": lease state");
    eq(result.eligible.every(j=>j.idempotencyKey===j.jobId),true,c.name+": stable identity");
    eq(result.deadLetters.length,result.counts.dead_letter+result.counts.review_required,c.name+": dead letter reconciliation");
  }else{eq(result.jobs.length,0,c.name);eq(result.deadLetters.length,0,c.name);eq(result.eligible.length,0,c.name);}
  names.push(c.name);
}
console.log(JSON.stringify({scope:"local synthetic Code-node replay and recovery regression",passed:names.length,expected:cases.length,assertions,cases:names,production_changes:false,external_effects:0,native_n8n_verified:false},null,2));
