import assert from 'node:assert/strict';
// Selected visible source predicates only. Offline synthetic data.
function prepare(j={}){const clean=u=>typeof u==='string'?u.trim():'';let homepage=clean(j.homepage_url),domain=clean(j.domain);if(!homepage&&domain)homepage=/^https?:\/\//i.test(domain)?domain:'https://'+domain;if(homepage&&!/^https?:\/\//i.test(homepage))homepage='https://'+homepage;let origin='',valid=false;try{if(homepage){const p=new URL(homepage);origin=p.origin;valid=!!p.hostname&&p.hostname.indexOf('.')>-1;}}catch{}
 const run=clean(j.run_type)||'weekly',d=Number(j.crawl_limit_daily)||20,w=Number(j.crawl_limit_weekly)||100,m=Number(j.crawl_limit_monthly)||500;let limit=run==='daily'?d:run==='monthly'?m:w;if(j.test_mode===true)limit=Math.min(limit,5);
 return {homepage,origin,valid,robots:clean(j.robots_url)||(origin?origin+'/robots.txt':''),sitemap:clean(j.sitemap_url)||(origin?origin+'/sitemap.xml':''),limit,timeout:Number(j.http_timeout)||15000};}
const locs=xml=>[...xml.matchAll(/<loc>\s*([^<]+?)\s*<\/loc>/gi)].map(m=>m[1].trim());
function parse(xml){const l=locs(xml);return /<sitemapindex[\s>]/i.test(xml)&&l.length?l.slice(0,15).map(url=>({url,is_child:true})):[{url:'',is_child:false}];}
function health(cfg,hp={},rb={},sm={},children=[]){const failed=[],status=Number(hp.statusCode)||0; if(!status)failed.push('homepage_fetch');const rbStatus=Number(rb.statusCode)||0,smStatus=Number(sm.statusCode)||0;if(!rbStatus)failed.push('robots_fetch');if(!smStatus)failed.push('sitemap_fetch');
 const final=status>=300&&status<400&&hp.headers?.location?new URL(hp.headers.location,cfg.homepage).href:cfg.homepage;
 const body=sm.body||'',index=/<sitemapindex[\s>]/i.test(body),raw=index?[]:locs(body);let count=0;
 for(const c of children){const b=c.body||'';if(/<urlset[\s>]/i.test(b)||/<sitemapindex[\s>]/i.test(b)){count++;raw.push(...locs(b).filter(u=>!/\.xml(\?|$)/i.test(u)));}}
 raw.unshift(final);
 const normalized=[],seen={};for(const u of raw){try{const p=new URL(u,cfg.origin);p.hash='';const keep=[];p.searchParams.forEach((v,k)=>{if(!/^(utm_|gclid|fbclid|mc_|_hs|ref$|ref_)/i.test(k))keep.push([k,v]);});p.search='';keep.forEach(([k,v])=>p.searchParams.append(k,v));if(!seen[p.href]){seen[p.href]=true;normalized.push(p.href);}}catch{}}
 return {status:status>=200&&status<400?'ok':'warning',ssl_ok:/^https:\/\//i.test(cfg.homepage)&&status>0,final,failed,robotsAccessible:rbStatus>=200&&rbStatus<400,blocked:/User-agent:\s*\*[\s\S]*?Disallow:\s*\/\s*(\n|$)/i.test(rb.body||''),sitemapFound:smStatus>=200&&smStatus<400,childCount:count,normalized,selected:normalized.slice(0,cfg.limit)};}
const base='https://example.invalid',cfg=prepare({domain:'example.invalid'}),ok={statusCode:200};
const cases=[
['default weekly limit',()=>assert.equal(cfg.limit,100)],
['daily and monthly caps',()=>assert.deepEqual([prepare({run_type:'daily'}).limit,prepare({run_type:'monthly'}).limit],[20,500])],
['test cap',()=>assert.equal(prepare({test_mode:true}).limit,5)],
['negative limit and timeout retained',()=>assert.deepEqual([prepare({crawl_limit_weekly:-1}).limit,prepare({http_timeout:-1}).timeout],[-1,-1])],
['custom sitemap cross-origin accepted',()=>assert.equal(prepare({domain:'example.invalid',sitemap_url:'https://other.invalid/sitemap.xml'}).sitemap,'https://other.invalid/sitemap.xml')],
['index capped 15',()=>assert.equal(parse('<sitemapindex>'+Array.from({length:20},(_,i)=>'<loc>'+base+'/'+i+'.xml</loc>').join('')+'</sitemapindex>').length,15)],
['non-index sentinel resolves fallback homepage',()=>{const r=parse('<urlset/>')[0];assert.equal(r.url||cfg.homepage,base);}],
['robots 403 sitemap 500 leave ok status',()=>{const r=health(cfg,ok,{statusCode:403},{statusCode:500});assert.deepEqual([r.status,r.robotsAccessible,r.sitemapFound,r.failed],['ok',false,false,[]]);}],
['homepage 500 still ssl_ok',()=>assert.equal(health(cfg,{statusCode:500}).ssl_ok,true)],
['redirect considered up without destination verification',()=>assert.equal(health(cfg,{statusCode:302,headers:{location:'/new'}}).status,'ok')],
['robots unrelated agent blanket false-positive',()=>assert.equal(health(cfg,ok,{body:'User-agent: *\nAllow: /\nUser-agent: OtherBot\nDisallow: /\n'}).blocked,true)],
['sitemap 200 HTML treated found',()=>assert.equal(health(cfg,ok,ok,{statusCode:200,body:'<html/>'}).sitemapFound,true)],
['child error XML accepted by body predicate',()=>assert.equal(health(cfg,ok,ok,ok,[{statusCode:500,body:'<urlset><loc>'+base+'/a</loc></urlset>'}]).childCount,1)],
['cross-origin and non-HTTP URLs pass normalization',()=>{const a=health(cfg,ok,ok,{body:'<loc>https://other.invalid/a</loc><loc>file:///fixture</loc>'}).normalized;assert.ok(a.includes('https://other.invalid/a')&&a.includes('file:///fixture'));}],
['tracking and fragments deduplicate',()=>assert.equal(health(cfg,ok,ok,{body:'<loc>'+base+'/?utm_source=test#fragment</loc>'}).normalized.length,1)],
['nested sitemap loc XML filtered not recursively expanded',()=>assert.equal(health(cfg,ok,ok,ok,[{body:'<sitemapindex><loc>'+base+'/nested.xml</loc></sitemapindex>'}]).normalized.length,1)]
];for(const [name,fn] of cases){fn();console.log('PASS',name);}console.log(cases.length+' synthetic checks passed; no requests made.');
