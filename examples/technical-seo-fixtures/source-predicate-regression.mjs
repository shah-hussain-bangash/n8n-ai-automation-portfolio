import assert from 'node:assert/strict';
// Isolated reproductions of selected visible predicates; not a workflow export.
function expand(j={}) {
  const urls=Array.isArray(j.crawl_urls)?j.crawl_urls:[];
  const timeout=Number(j.http_timeout)||15000;
  return urls.length?urls.map(url=>({url,http_timeout_ms:timeout})):[{url:'',http_timeout_ms:timeout,_empty:true}];
}
function checks(src,resp={}) {
  if(src._empty)return {skipped:true,findings:[]};
  const status=Number(resp.statusCode)||0, html=typeof resp.body==='string'?resp.body:typeof resp.data==='string'?resp.data:'', headers=resp.headers||{}, findings=[];
  const add=(type,severity)=>findings.push({type,severity});
  if(!status)add('fetch_failed','P1');else if(status>=500)add('server_error_5xx','P0');else if(status===404)add('not_found_404','P1');else if(status>=400)add('client_error_4xx','P2');
  if(status>=300&&status<400)add('redirect','P3');
  let parsed;try{parsed=new URL(src.url)}catch{}
  const robots=src.robots_body||'';
  if(parsed&&/User-agent:\s*\*/i.test(robots)){
    for(const d of robots.match(/Disallow:\s*([^\s]+)/gi)||[]){
      const path=d.replace(/Disallow:\s*/i,'').trim();
      if(path&&parsed.pathname.indexOf(path)===0){add('blocked_by_robots','P1');break;}
    }
  }
  const canonical=html.match(/<link[^>]+rel=["']canonical["'][^>]*>/gi)||[];
  if(!canonical.length)add('canonical_missing','P2');
  if(canonical.length>1)add('canonical_conflict','P1');
  if(!/<meta[^>]+name=["']viewport["']/i.test(html))add('viewport_missing','P2');
  if(!/<html[^>]+lang=/i.test(html))add('html_lang_missing','P3');
  if(!headers['content-encoding'])add('no_compression_header','P4');
  const sitemap=Array.isArray(src.sitemap_urls)?src.sitemap_urls:[];
  if(sitemap.length&&parsed&&!sitemap.some(s=>String(s).replace(/\/$/,'')===parsed.href.replace(/\/$/,''))&&status>=200&&status<300)add('not_in_sitemap','P3');
  return {status_code:status||null,findings};
}
const src={url:'https://example.invalid/private/public'};
const has=(result,type)=>result.findings.some(f=>f.type===type);
const cases=[
['empty placeholder still present',()=>assert.deepEqual(expand(),[{url:'',http_timeout_ms:15000,_empty:true}])],
['negative timeout retained',()=>assert.equal(expand({http_timeout:-1})[0].http_timeout_ms,-1)],
['duplicate input URLs retained',()=>assert.equal(expand({crawl_urls:[src.url,src.url]}).length,2)],
['non-HTTP URL passed through',()=>assert.equal(expand({crawl_urls:['file:///fixture']})[0].url,'file:///fixture')],
['placeholder skipped only in check',()=>assert.equal(checks({_empty:true}).skipped,true)],
['503 classified P0',()=>assert.deepEqual(checks(src,{statusCode:503}).findings[0],{type:'server_error_5xx',severity:'P0'})],
['404 classified P1',()=>assert.deepEqual(checks(src,{statusCode:404}).findings[0],{type:'not_found_404',severity:'P1'})],
['304 classified redirect',()=>assert.equal(has(checks(src,{statusCode:304}),'redirect'),true)],
['failed fetch produces missing HTML findings',()=>{const r=checks(src);assert.ok(has(r,'fetch_failed')&&has(r,'canonical_missing')&&has(r,'viewport_missing'));}],
['robots Allow not evaluated',()=>assert.equal(has(checks({...src,robots_body:'User-agent: *\nDisallow: /private\nAllow: /private/public'}),'blocked_by_robots'),true)],
['unrelated agent disallow matched',()=>assert.equal(has(checks({...src,robots_body:'User-agent: *\nAllow: /\nUser-agent: OtherBot\nDisallow: /private'}),'blocked_by_robots'),true)],
['empty sitemap not flagged',()=>assert.equal(has(checks({...src,sitemap_urls:[]},{statusCode:200}),'not_in_sitemap'),false)],
['failed page still counted by non-skipped aggregate',()=>assert.equal([checks(src),checks({_empty:true})].filter(p=>!p.skipped).length,1)],
['mixed-case compression header not recognized',()=>assert.equal(has(checks(src,{headers:{'Content-Encoding':'gzip'}}),'no_compression_header'),true)]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' synthetic predicate checks passed; no HTTP request made.');
