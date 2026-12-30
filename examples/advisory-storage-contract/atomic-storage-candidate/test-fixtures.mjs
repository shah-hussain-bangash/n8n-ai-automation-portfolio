import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const wf=JSON.parse(readFileSync(new URL('./workflow.json',import.meta.url)));
const seed=new Function(wf.nodes[1].parameters.jsCode)()[0].json;
const run=input=>new Function('$input',wf.nodes[2].parameters.jsCode)({first:()=>({json:input})})[0].json;
const cases=[];
const test=(name,change,status,verify=()=>{})=>{const x=structuredClone(seed);change(x);const y=run(x);assert.equal(y.status,status,name);assert.equal(y.writeEnabled,false);assert.equal(y.providerRequests,0);if(status==='invalid_input')assert.equal(y.bundle,null);verify(y);cases.push(name);};
if(process.argv[2]==='--plan'){const raw=readFileSync(0,'utf8');console.log(JSON.stringify(run(raw?JSON.parse(raw):seed)));process.exit(0);}
if(process.argv[2]==='--seed'){console.log(JSON.stringify(seed));process.exit(0);}
const ok=(n,f,v)=>test(n,f,'validated_plan',v),bad=(n,f)=>test(n,f,'invalid_input');
ok('baseline',()=>{},y=>{assert.deepEqual(y.plannedCounts,{websites:1,seo_runs:1,seo_issues:2,keyword_opportunities:1,pagespeed_results:1,analytics_snapshots:1});assert.equal(y.bundle.analytics.sessions,null);assert.equal(y.bundle.analytics.clicks,0);assert.equal(y.persistenceStatus,'not_attempted');});
ok('order normalized',x=>x.issues.reverse(),y=>assert.deepEqual(y.bundle,run(seed).bundle));
ok('empty child sets',x=>{x.issues=[];x.keywords=[];x.performance=[];},y=>assert.equal(y.plannedCounts.seo_issues,0));
ok('null score',x=>x.overallScore=null,y=>assert.equal(y.bundle.overallScore,null));
ok('zero score',x=>x.overallScore=0,y=>assert.equal(y.bundle.overallScore,0));
bad('invalid site',x=>x.siteId='real');bad('blank run',x=>x.runId=' ');bad('foreign origin',x=>x.siteUrl='https://other.invalid/');bad('unknown input field',x=>x.raw='fixture');bad('score bounds',x=>x.overallScore=101);bad('score type',x=>x.overallScore='72');bad('issue limit',x=>x.issues=Array(101).fill(x.issues[0]));bad('duplicate issue',x=>x.issues.push(x.issues[0]));bad('wrong severity',x=>x.issues[0].severity='P9');bad('unknown category',x=>x.issues[0].category='other');bad('nonfixture issue ID',x=>x.issues[0].issueKey='constructor');bad('query URL',x=>x.issues[0].url+='?x=1');bad('unknown issue field',x=>x.issues[0].raw='fixture');bad('duplicate keyword',x=>x.keywords.push(x.keywords[0]));bad('query length',x=>x.keywords[0].query='fixture '+'a'.repeat(121));bad('negative count',x=>x.keywords[0].clicks=-1);bad('clicks exceed impressions',x=>x.keywords[0].clicks=51);bad('duplicate performance',x=>x.performance.push(x.performance[0]));bad('wrong strategy',x=>x.performance[0].strategy='tablet');bad('fractional count',x=>x.analytics.sessions=0.5);bad('analytics missing key',x=>delete x.analytics.sessions);bad('analytics impossible counts',x=>x.analytics.clicks=51);
assert.equal(wf.active,false);assert.ok(wf.nodes.every(n=>!n.credentials));console.log(JSON.stringify({passed:cases.length,failed:0,cases},null,2));
