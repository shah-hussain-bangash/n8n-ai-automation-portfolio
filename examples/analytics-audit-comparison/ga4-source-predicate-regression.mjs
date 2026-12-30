import assert from 'node:assert/strict';
// Selected source predicates, fictional GA4 response only.
function analyze(rep={},land={}){
 const status=Number(rep.statusCode)||0;if(status<200||status>=300)return {status:'data_unavailable',ga4:null};
 const body=rep.body||{}, headers=(body.metricHeaders||[]).map(h=>h.name), rows=body.rows||[];
 function sumMetric(name){let s=0;const i=headers.indexOf(name);if(i<0)return null;rows.forEach(r=>{s+=Number((r.metricValues?.[i]||{}).value)||0;});return s;}
 const sessions=sumMetric('sessions'), users=sumMetric('totalUsers'), engagementRate=sumMetric('engagementRate'), avgDuration=sumMetric('averageSessionDuration'), conversions=sumMetric('conversions');
 const lb=land.body||{},idx=(lb.metricHeaders||[]).map(h=>h.name).indexOf('sessions');
 const landing=(lb.rows||[]).slice(0,50).map(r=>({landing_page:r.dimensionValues?.[0]?.value,sessions:Number((r.metricValues?.[idx]||{}).value)||0}));
 const findings=[];if(sessions!==null&&sessions===0)findings.push('no_ga4_sessions');if(engagementRate!==null&&engagementRate/(rows.length||1)<.4)findings.push('low_engagement');
 return {status:'ok',ga4:{totals:{sessions,users,engagementRate,avgDuration,conversions},landing,findings}};
}
const metricHeaders=['sessions','totalUsers','engagementRate','averageSessionDuration','conversions'].map(name=>({name}));
const row=(channel,period,values)=>({dimensionValues:[{value:channel},{value:period}],metricValues:values.map(value=>({value:String(value)}))});
const res=(rows,statusCode=200)=>({statusCode,body:{metricHeaders,rows}});
const a=row('Organic Search','current',[100,80,.8,30,4]),b=row('Organic Search','previous',[60,50,.5,20,2]),c=row('Direct','current',[10,9,.1,5,1]);
const cases=[
['summary HTTP error unavailable',()=>assert.equal(analyze(res([],403)).status,'data_unavailable')],
['two periods summed into one total',()=>assert.equal(analyze(res([a,b])).ga4.totals.sessions,160)],
['channel groups summed rather than organic isolated',()=>assert.equal(analyze(res([a,c])).ga4.totals.sessions,110)],
['user counts added across breakdowns',()=>assert.equal(analyze(res([a,b,c])).ga4.totals.users,139)],
['rates summed to above 100 percent',()=>assert.equal(analyze(res([a,b])).ga4.totals.engagementRate,1.3)],
['average durations added',()=>assert.equal(analyze(res([a,b])).ga4.totals.avgDuration,50)],
['unweighted low engagement signal',()=>{const x=row('Direct','current',[1,1,0,1,0]),y=row('Organic Search','current',[100,90,.7,30,0]);assert.ok(analyze(res([x,y])).ga4.findings.includes('low_engagement'));}],
['conversion totals combined across dates',()=>assert.equal(analyze(res([a,b])).ga4.totals.conversions,6)],
['landing HTTP failure looks empty',()=>{const v=analyze(res([a]),{statusCode:403});assert.equal(v.status,'ok');assert.deepEqual(v.ga4.landing,[]);}],
['missing landing session header maps zero',()=>assert.equal(analyze(res([a]),{body:{metricHeaders:[],rows:[a]}}).ga4.landing[0].sessions,0)],
['landing truncated at fifty',()=>assert.equal(analyze(res([a]),res(Array(60).fill(a))).ga4.landing.length,50)],
['empty summary with metric headers flags zero',()=>assert.ok(analyze(res([])).ga4.findings.includes('no_ga4_sessions'))],
['missing summary metric header stays null',()=>assert.equal(analyze({statusCode:200}).ga4.totals.sessions,null)],
['malformed metric value coerces zero',()=>assert.equal(analyze(res([row('Direct','current',['bad',1,.1,5,0])])).ga4.totals.sessions,0)]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' synthetic checks passed; no provider request.');
