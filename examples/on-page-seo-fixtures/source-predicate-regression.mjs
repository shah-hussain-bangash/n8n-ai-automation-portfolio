import assert from 'node:assert/strict';
// Offline selected visible source predicates, not an export or connected audit.
const page=(url,extracted)=>({url,extracted});
function analyse(input){
 const items=input.filter(p=>!p.skipped&&p.url); const titleMap={},h1Map={};
 for(const p of items){const e=p.extracted||{};if(e.title)titleMap[e.title]=(titleMap[e.title]||0)+1;for(const h of e.h1||[])if(h)h1Map[h]=(h1Map[h]||0)+1;}
 return items.map(p=>{const e=p.extracted||{}, f=[];
 if(!e.title)f.push('title_missing');else{if(e.title_length<30)f.push('title_too_short');if(e.title_length>65)f.push('title_too_long');if(titleMap[e.title]>1)f.push('title_duplicate');}
 if(!e.meta_description)f.push('meta_description_missing');else{if(e.meta_description_length<70)f.push('meta_description_short');if(e.meta_description_length>160)f.push('meta_description_long');}
 if(e.h1_count===0)f.push('h1_missing');if(e.h1_count>1)f.push('h1_multiple');for(const h of e.h1||[])if(h1Map[h]>1)f.push('h1_duplicate');
 if(e.word_count<300)f.push('thin_content');if(e.images_missing_alt>0)f.push('image_alt_missing');
 if(e.internal_link_count===0)f.push('orphan_indicator');else if(e.internal_link_count<3)f.push('weak_internal_linking');
 return f;});
}
function collect(j){function dedupe(arr,cap){const seen={},out=[];for(const l of arr){if(!seen[l.href]){seen[l.href]=true;out.push(l);}if(out.length>=cap)break;}return out;}
 const list=dedupe(j.internal_links||[],60).map(l=>({kind:'internal',href:l.href,source:l.source})).concat(dedupe(j.external_links||[],30).map(l=>({kind:'external',href:l.href,source:l.source})));
 return list.length?list:[{_nolinks:true}];}
function classify(responses,reqs){return responses.flatMap((r,i)=>{const m=reqs[i]||{},status=Number(r.statusCode)||0;if(m._nolinks)return[];const kind=m.kind==='external'?'external':'internal';if(!status)return[{source:m.source,type:'broken_'+kind+'_link',severity:'P2'}];if(status>=400)return[{source:m.source,type:'broken_'+kind+'_link',severity:kind==='external'?'P3':'P2'}];if(status>=300&&status<400)return[{source:m.source,type:'redirected_'+kind+'_link',severity:'P3'}];return[];});}
const base='https://example.invalid/', a=base+'a',b=base+'b';
const cases=[
['title boundary 29 and 30',()=>{const f=analyse([page(a,{title:'a',title_length:29}),page(b,{title:'b',title_length:30})]);assert.ok(f[0].includes('title_too_short'));assert.ok(!f[1].includes('title_too_short'));}],
['case-sensitive title duplicates',()=>assert.ok(analyse([page(a,{title:'Example'}),page(b,{title:'example'})]).every(f=>!f.includes('title_duplicate')))],
['same heading repeated within page triggers duplicate',()=>assert.equal(analyse([page(a,{h1:['Same','Same'],h1_count:2})])[0].filter(x=>x==='h1_duplicate').length,2)],
['word threshold 299 versus 300',()=>{const f=analyse([page(a,{word_count:299}),page(b,{word_count:300})]);assert.ok(f[0].includes('thin_content'));assert.ok(!f[1].includes('thin_content'));}],
['failed status still missing metadata',()=>assert.ok(analyse([page(a,{status_code:503,word_count:0,h1_count:0,internal_link_count:0})])[0].includes('title_missing'))],
['outgoing zero marks orphan indicator',()=>assert.ok(analyse([page(a,{internal_link_count:0})])[0].includes('orphan_indicator'))],
['global sampling cap',()=>{const l=Array.from({length:100},(_,i)=>({href:base+i,source:a}));assert.equal(collect({internal_links:l,external_links:l}).length,90);}],
['dedup retains only first source',()=>assert.deepEqual(collect({internal_links:[{href:base,source:a},{href:base,source:b}]}),[{kind:'internal',href:base,source:a}])],
['empty sentinel triggers URL fallback expression',()=>{const m=collect({})[0];assert.equal(m._nolinks,true);assert.equal(m.href||'https://example.com','https://example.com');}],
['sentinel excluded later',()=>assert.deepEqual(classify([{statusCode:404}],collect({})),[])],
['no response marked broken external P2',()=>assert.equal(classify([{}],[{kind:'external',source:a}])[0].severity,'P2')],
['external HTTP 403 marked broken P3',()=>assert.equal(classify([{statusCode:403}],[{kind:'external',source:a}])[0].severity,'P3')],
['304 marked redirect',()=>assert.equal(classify([{statusCode:304}],[{kind:'internal',source:a}])[0].type,'redirected_internal_link')],
['position-based attribution if first response omitted',()=>assert.equal(classify([{statusCode:404}],[{source:a},{source:b}])[0].source,a)]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' isolated checks passed; no network used.');
