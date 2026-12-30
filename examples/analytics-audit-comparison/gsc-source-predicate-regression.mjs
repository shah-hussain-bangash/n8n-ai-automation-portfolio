import assert from 'node:assert/strict';
// Selected visible GSC source predicates. Synthetic inputs only, no HTTP.
function windows(end_date){
 const d=offset=>{const dt=new Date(end_date);dt.setUTCDate(dt.getUTCDate()-offset);return dt.toISOString().slice(0,10);};
 return {cur28_start:d(30),cur28_end:d(3),prev28_start:d(58),prev28_end:d(31),cur7_start:d(9),cur7_end:d(3),prev7_start:d(16),prev7_end:d(10),day_cur:d(3),day_prev:d(4)};
}
function analyze(curResp,prevResp){
 const status=Number(curResp.statusCode)||0;if(status<200||status>=300)return {status:'data_unavailable',gsc:null};
 const cur=curResp.body?.rows||[],prev=prevResp.body?.rows||[],key=r=>(r.keys||[]).join(' | '),pm={};prev.forEach(r=>pm[key(r)]=r);
 let clicks=0,impressions=0;const opportunities=[],movements=[],positions=[],curKeys={};
 for(const r of cur){const c=r.clicks||0,i=r.impressions||0,ctr=r.ctr||0,pos=r.position||0;clicks+=c;impressions+=i;curKeys[key(r)]=true;
 if(i>=100&&ctr<.02)opportunities.push('high_impression_low_ctr');else if(pos>=4&&pos<=10&&c<i*.05)opportunities.push('quick_win_pos_4_10');
 if(pos>=4&&pos<=10)positions.push(r);
 const p=pm[key(r)];if(p){const change=p.clicks?(c-p.clicks)/p.clicks:c>0?1:0;const pc=(p.position||0)-pos;if(change<=-.25&&p.clicks>=5)movements.push('clicks_drop');if(pc<=-3)movements.push('ranking_decline');}}
 const lost=prev.filter(r=>!curKeys[key(r)]&&(r.clicks||0)>=5);
 const prevClicks=prev.reduce((a,r)=>a+(r.clicks||0),0);
 return {status:'ok',clicks,impressions,ctr:impressions?+((clicks/impressions)*100).toFixed(2):0,prevClicks,change:prevClicks?+(((clicks-prevClicks)/prevClicks)*100).toFixed(1):null,opportunities:opportunities.slice(0,100),positions:positions.slice(0,50),movements:movements.slice(0,100),lost:lost.slice(0,50)};
}
const row=(q,c=5,i=100,ctr=.05,p=5)=>({keys:[q,'https://example.invalid/'],clicks:c,impressions:i,ctr,position:p}),res=(rows,statusCode=200)=>({statusCode,body:{rows}});
const cases=[
 ['adjacent inclusive 28-day windows',()=>{const w=windows('2026-12-30');assert.deepEqual([w.cur28_start,w.cur28_end,w.prev28_start,w.prev28_end],['2026-11-30','2026-12-27','2026-11-02','2026-11-29']);}],
 ['invalid date fails ISO conversion',()=>assert.throws(()=>windows('bad-date'),RangeError)],
 ['current API error unavailable',()=>assert.equal(analyze(res([],403),res([])).status,'data_unavailable')],
 ['previous API error masked by zero subtotal',()=>{const r=analyze(res([row('a')]),res([],403));assert.deepEqual([r.status,r.prevClicks,r.change],['ok',0,null]);}],
 ['current 200 without rows defaults to zero',()=>assert.equal(analyze({statusCode:200},res([])).clicks,0)],
 ['weighted aggregate CTR',()=>assert.equal(analyze(res([row('a',5,100),row('b',10,900)]),res([])).ctr,1.5)],
 ['sample missing prior row marked lost',()=>assert.equal(analyze(res([row('a')]),res([row('b')])).lost.length,1)],
 ['low CTR boundary',()=>{const r=analyze(res([row('a',1,100,.019,15),row('b',2,100,.02,15)]),res([]));assert.equal(r.opportunities.length,1);}],
 ['click drop boundary',()=>assert.ok(analyze(res([row('a',6)]),res([row('a',8)])).movements.includes('clicks_drop'))],
 ['rank decline boundary',()=>assert.ok(analyze(res([row('a',5,100,.05,8)]),res([row('a',5,100,.05,5)])).movements.includes('ranking_decline'))],
 ['key delimiter collision',()=>{const a={keys:['a | b','c']},b={keys:['a','b | c']};assert.equal(a.keys.join(' | '),b.keys.join(' | '));}],
 ['opportunity and position truncation',()=>{const r=analyze(res(Array.from({length:120},(_,i)=>row(String(i),1,100,.01,5))),res([]));assert.deepEqual([r.opportunities.length,r.positions.length],[100,50]);}],
 ['prior zero denominator stays null',()=>assert.equal(analyze(res([row('a')]),res([row('a',0)])).change,null)],
 ['500-row sample total not larger population',()=>assert.equal(analyze(res(Array.from({length:500},(_,i)=>row(String(i),1))),res([])).clicks,500)]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' synthetic checks passed; no provider calls.');
