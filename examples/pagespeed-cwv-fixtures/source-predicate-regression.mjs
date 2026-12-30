import assert from 'node:assert/strict';
// Selected visible source predicates, synthetic fixtures only.
function build(j={}){let urls=Array.isArray(j.target_urls)?j.target_urls.filter(Boolean):[];let sample=j.run_type==='daily'?4:j.run_type==='monthly'?25:10;const cap=Number(j.pagespeed_limit)||sample;sample=Math.min(sample,cap);urls=urls.slice(0,sample);return urls.length?urls.flatMap(url=>['mobile','desktop'].map(strategy=>({url,strategy}))):[{_empty:true}];}
function parse(req,resp={}){if(req._empty)return {skipped:true};const status=Number(resp.statusCode)||0;if(status<200||status>=300)return {status:'data_unavailable'};
 const body=resp.body||{},lh=body.lighthouseResult||{},audits=lh.audits||{},cats=lh.categories||{};
 const num=a=>audits[a]&&typeof audits[a].numericValue==='number'?audits[a].numericValue:null;
 const perf=cats.performance&&typeof cats.performance.score==='number'?Math.round(cats.performance.score*100):null;
 const lcp=num('largest-contentful-paint'),cls=num('cumulative-layout-shift'),inp=num('interaction-to-next-paint')||num('experimental-interaction-to-next-paint');
 function classify(metric,v){if(v===null)return 'unknown';const t={lcp:[2500,4000],cls:[.1,.25],inp:[200,500]}[metric];return v<=t[0]?'Good':v<=t[1]?'Needs Improvement':'Poor';}
 const field=k=>{const m=body.loadingExperience?.metrics?.[k];return m?{percentile:m.percentile,category:m.category}:null;};
 const findings=[];if(perf!==null&&perf<50)findings.push('poor_performance_score');if(classify('lcp',lcp)==='Poor')findings.push('poor_lcp');if(classify('cls',cls)==='Poor')findings.push('poor_cls');if(classify('inp',inp)==='Poor')findings.push('poor_inp');
 return {status:'ok',perf,lcp,cls,inp,fieldLcp:field('LARGEST_CONTENTFUL_PAINT_MS'),findings};}
function aggregate(items){const results=items.filter(r=>!r.skipped);return {status:results.length?'ok':'skipped',count:results.length};}
const urls=Array.from({length:30},(_,i)=>'https://example.invalid/'+i),req={url:urls[0],strategy:'mobile'},ok=body=>({statusCode:200,body}),audit=(key,value)=>({lighthouseResult:{audits:{[key]:{numericValue:value}}}});
const cases=[
['daily cap eight requests',()=>assert.equal(build({target_urls:urls,run_type:'daily'}).length,8)],
['weekly and monthly bounds',()=>assert.deepEqual([build({target_urls:urls}).length,build({target_urls:urls,run_type:'monthly'}).length],[20,50])],
['explicit cap',()=>assert.equal(build({target_urls:urls,pagespeed_limit:2}).length,4)],
['zero cap replaced by default',()=>assert.equal(build({target_urls:urls,pagespeed_limit:0}).length,20)],
['negative cap can exceed cadence',()=>assert.equal(build({target_urls:urls,pagespeed_limit:-1}).length,58)],
['duplicates retained',()=>assert.equal(build({target_urls:[urls[0],urls[0]]}).length,4)],
['empty sentinel skipped by parser',()=>assert.equal(parse(build({})[0]).skipped,true)],
['429 unavailable',()=>assert.equal(parse(req,{statusCode:429}).status,'data_unavailable')],
['empty successful body ok with unknown metrics',()=>{const r=parse(req,ok({}));assert.deepEqual([r.status,r.perf,r.lcp],['ok',null,null]);}],
['zero performance score retained',()=>assert.ok(parse(req,ok({lighthouseResult:{categories:{performance:{score:0}}}})).findings.includes('poor_performance_score'))],
['zero INP falls through to missing',()=>assert.equal(parse(req,ok(audit('interaction-to-next-paint',0))).inp,null)],
['field poor LCP does not create lab finding',()=>{const r=parse(req,ok({loadingExperience:{metrics:{LARGEST_CONTENTFUL_PAINT_MS:{percentile:5000,category:'SLOW'}}}}));assert.equal(r.fieldLcp.category,'SLOW');assert.deepEqual(r.findings,[]);}],
['lab poor LCP produces finding with no field evidence',()=>{const r=parse(req,ok(audit('largest-contentful-paint',4001)));assert.ok(r.findings.includes('poor_lcp'));assert.equal(r.fieldLcp,null);}],
['all unavailable aggregate reports ok',()=>assert.deepEqual(aggregate([parse(req,{statusCode:429}),parse(req,{statusCode:500})]),{status:'ok',count:2})],
['all skipped aggregate skipped',()=>assert.equal(aggregate([{skipped:true}]).status,'skipped')]
];for(const [n,f] of cases){f();console.log('PASS',n);}console.log(cases.length+' synthetic checks passed; no provider requests.');
