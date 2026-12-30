import assert from 'node:assert/strict';
// Selected visible source predicates; synthetic fixtures, no provider access.
function sig(t){return (t||'').toLowerCase().replace(/[^a-z0-9 ]/g,'').split(/\s+/).filter(Boolean).slice(0,40).join(' ');}
function content(e={},business='property',location='dubai',year=2026){
 const low=((e.first_paragraph||'')+' '+(e.title||'')+' '+(e.meta_description||'')).toLowerCase(),f=[];
 if((e.word_count||0)<300)f.push('thin');else if((e.word_count||0)<600)f.push('shallow');
 if(!/(contact|call|enquire|inquire|book|get in touch|request|download|subscribe|buy|register)/i.test(low))f.push('missing_cta');
 const words=low.replace(/[^a-z0-9 ]/g,'').split(/\s+/).filter(w=>w.length>3);const freq={};let max=0;for(const w of words){freq[w]=(freq[w]||0)+1;max=Math.max(max,freq[w]);}if(max>=6&&words.length<40)f.push('stuffing');
 const years=(low.match(/20[0-2][0-9]/g)||[]).map(Number);if(years.length&&Math.max(...years)<year-2)f.push('outdated');
 if(location&&!low.includes(location))f.push('location_gap');
 if(/real estate|property|realty|broker/.test(business)&&/(payment plan|handover|roi|return on investment|yield)/i.test(low)&&!/(subject to|disclaimer|not guaranteed|indicative|terms apply)/i.test(low))f.push('roi_review');
 return f;
}
function category(r){if(r.position>=4&&r.position<=10&&r.ctr<5)return 'Quick Win';if(r.impressions>=100&&r.ctr<2)return 'High Impression Low CTR';if(r.position>=4&&r.position<=10)return 'Position 4-10';if(r.position>10&&r.position<=20)return 'Position 11-20';if(r.position>20&&r.position<=30)return 'Position 21-30';return 'Content Expansion';}
function score(r){return Math.round(Math.log10((r.impressions||0)+1)*25 + Math.max(0,31-(r.position||31))*2+Math.max(0,10-(r.ctr||0))*2);}
function engine(gsc){if(!gsc||!gsc.opportunities)return {status:'data_unavailable',rows:[]};const seen={},ops=[],byQuery={};for(const r of [...(gsc.positions?.p4_10||[]),...(gsc.positions?.p11_20||[]),...(gsc.positions?.p21_30||[]),...gsc.opportunities]){const k=(r.query||'')+'|'+(r.page||'');if(seen[k])continue;seen[k]=true;ops.push({...r,category:category(r),opportunity_score:score(r)});}
 for(const o of ops){if(o.query)(byQuery[o.query]=byQuery[o.query]||[]).push(o.page);}
 for(const q of Object.keys(byQuery)){const pages=[...new Set(byQuery[q])];if(pages.length>1)ops.push({query:q,category:'Possible Cannibalization',opportunity_score:40});}
 return {status:'ok',rows:ops.sort((a,b)=>b.opportunity_score-a.opportunity_score).slice(0,100)};}
const a={query:'fixture',page:'/a',impressions:100,ctr:1,position:7};
const cases=[
['depth boundaries',()=>{assert.ok(content({word_count:299}).includes('thin'));assert.ok(content({word_count:300}).includes('shallow'));assert.ok(!content({word_count:600}).includes('shallow'));}],
['missing word count treated as zero',()=>assert.ok(content({}).includes('thin'))],
['non-Latin introduction signature lost',()=>assert.equal(sig('مرحبا بالعالم 中文'),'')],
['first forty words match despite different remainder',()=>assert.equal(sig('word '.repeat(40)+'alpha'),sig('word '.repeat(40)+'beta'))],
['unrelated substring can satisfy CTA',()=>assert.ok(!content({title:'booking history'}).includes('missing_cta'))],
['six repetitions detected',()=>assert.ok(content({title:'property '.repeat(6)}).includes('stuffing'))],
['forty words bypass repetition gate',()=>assert.ok(!content({title:'property '.repeat(40)}).includes('stuffing'))],
['ROI wording without disclaimer flagged',()=>assert.ok(content({title:'ROI estimate'}).includes('roi_review'))],
['disclaimer token suppresses unsupported claim indicator',()=>assert.ok(!content({title:'Guaranteed ROI; terms apply'}).includes('roi_review'))],
['historical year flagged',()=>assert.ok(content({title:'Founded 2006'}).includes('outdated'))],
['missing GSC unavailable but empty array ok',()=>{assert.equal(engine(null).status,'data_unavailable');assert.equal(engine({opportunities:[]}).status,'ok');}],
['quick win takes precedence over high impression low CTR',()=>assert.equal(category(a),'Quick Win')],
['first sample row retained',()=>assert.equal(engine({positions:{p4_10:[a]},opportunities:[{...a,impressions:999}]}).rows[0].impressions,100)],
['same query multiple pages flagged',()=>assert.ok(engine({opportunities:[a,{...a,page:'/b'}]}).rows.some(r=>r.category==='Possible Cannibalization'))],
['case variants not grouped',()=>assert.ok(!engine({opportunities:[a,{...a,page:'/b',query:'Fixture'}]}).rows.some(r=>r.category==='Possible Cannibalization'))],
['100-row cap can drop cannibalization signal',()=>{const rows=Array.from({length:100},(_,i)=>({...a,query:'q'+i,impressions:10000}));assert.ok(!engine({opportunities:[...rows,a,{...a,page:'/b'}]}).rows.some(r=>r.category==='Possible Cannibalization'));}]
];
for(const [name,fn] of cases){fn();console.log('PASS',name);}
console.log(cases.length+' synthetic checks passed; no provider calls.');
