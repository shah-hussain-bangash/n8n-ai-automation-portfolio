import assert from 'node:assert/strict';
function check(input={}) {
  const mode=input.mode||'alert', p=input.payload||{}, test=input.test_mode===true;
  let email=input.email_enabled===true;
  const rank={P0:0,P1:1,P2:2,P3:3,P4:4};
  const critical=(Array.isArray(p.issues)?p.issues:[]).filter(i=>['P0','P1'].includes(i.severity)&&['New','Worsened'].includes(i.status)).sort((a,b)=>rank[a.severity]-rank[b.severity]);
  const major=(Array.isArray(p.anomalies)?p.anomalies:[]).filter(a=>['P0','P1'].includes(a.severity));
  if(mode==='alert'&&!critical.length&&!major.length)return {skip:true};
  if(mode==='portfolio'&&test)email=false;
  const s=p.summary||p;
  return {skip:false,email,testPrefix:test?'[TEST] ':'',headline:critical[0]?.severity||major[0]?.severity,checked:s.websites_checked!=null?s.websites_checked:'n/a',improving:(p.top_improving||[]).slice(0,10).length,declining:(p.top_declining||[]).slice(0,10).length};
}
const issue=(severity,status)=>({severity,status});
const alert=(issues,anomalies=[])=>check({payload:{issues,anomalies}});
const cases=[
['empty skipped',()=>assert.equal(alert([]).skip,true)],
['unchanged P0 skipped',()=>assert.equal(alert([issue('P0','Unchanged')]).skip,true)],
['resolved P1 skipped',()=>assert.equal(alert([issue('P1','Resolved')]).skip,true)],
['new P2 skipped',()=>assert.equal(alert([issue('P2','New')]).skip,true)],
['new P1 eligible',()=>assert.equal(alert([issue('P1','New')]).skip,false)],
['worsened P0 outranks P1',()=>assert.equal(alert([issue('P1','New'),issue('P0','Worsened')]).headline,'P0')],
['major anomaly eligible without status',()=>assert.equal(alert([],[{severity:'P1'}]).skip,false)],
['digest preserves zero',()=>assert.equal(check({mode:'digest',payload:{summary:{websites_checked:0}}}).checked,0)],
['portfolio truncates both lists',()=>{const list=Array.from({length:12},()=>({}));const v=check({mode:'portfolio',payload:{top_improving:list,top_declining:list}});assert.deepEqual([v.improving,v.declining],[10,10]);}],
['test portfolio suppresses email',()=>assert.equal(check({mode:'portfolio',test_mode:true,email_enabled:true}).email,false)],
['test digest remains email enabled (observed gap)',()=>assert.equal(check({mode:'digest',test_mode:true,email_enabled:true}).email,true)],
['test alert remains email enabled (observed gap)',()=>assert.equal(check({test_mode:true,email_enabled:true,payload:{issues:[issue('P0','New')]}}).email,true)],
['string email flag is not enabled',()=>assert.equal(check({mode:'digest',email_enabled:'true'}).email,false)],
['test subject prefix',()=>assert.equal(check({mode:'digest',test_mode:true}).testPrefix,'[TEST] ')]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' synthetic predicate checks passed; no delivery attempted.');
