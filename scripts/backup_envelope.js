'use strict';
const crypto=require('node:crypto'),fs=require('node:fs');
const MAX=64*1024*1024;
const id=x=>typeof x==='string'&&/^[a-z][a-z0-9-]{0,63}$/.test(x);
const clock=x=>typeof x==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x;
const kinds=['base','wal','logical'];
const keys=['version','backupId','kind','createdAt','keyId','bytes','nonce','ciphertext','tag'];
function meta(m){
  if(!m||!id(m.backupId)||!kinds.includes(m.kind)||!clock(m.createdAt)||!id(m.keyId))throw Error('invalid_metadata');
  return {backupId:m.backupId,kind:m.kind,createdAt:m.createdAt,keyId:m.keyId};
}
function key(k){if(!Buffer.isBuffer(k)||k.length!==32)throw Error('invalid_key');return k;}
function aad(m){return Buffer.from(JSON.stringify([1,m.backupId,m.kind,m.createdAt,m.keyId,m.bytes]));}
function b64(x,n){
  if(typeof x!=='string'||x.length>Math.ceil(MAX/3)*4+4)throw Error('invalid_encoding');
  const v=Buffer.from(x,'base64');if(v.length!==n||v.toString('base64')!==x)throw Error('invalid_encoding');return v;
}
function seal(data,m,k){
  m=meta(m);key(k);if(!Buffer.isBuffer(data)||data.length===0||data.length>MAX)throw Error('invalid_archive_size');
  const header={version:1,...m,bytes:data.length},nonce=crypto.randomBytes(12);
  const cipher=crypto.createCipheriv('aes-256-gcm',k,nonce,{authTagLength:16});cipher.setAAD(aad(header));
  const ciphertext=Buffer.concat([cipher.update(data),cipher.final()]);
  return {...header,nonce:nonce.toString('base64'),ciphertext:ciphertext.toString('base64'),tag:cipher.getAuthTag().toString('base64')};
}
function open(e,expected,k){
  expected=meta(expected);key(k);
  if(!e||Array.isArray(e)||Object.keys(e).sort().join(',')!==[...keys].sort().join(',')||e.version!==1||
     !Number.isSafeInteger(e.bytes)||e.bytes<1||e.bytes>MAX)throw Error('invalid_envelope');
  const actual=meta(e);if(Object.keys(expected).some(k=>actual[k]!==expected[k]))throw Error('scope_mismatch');
  const nonce=b64(e.nonce,12),ciphertext=b64(e.ciphertext,e.bytes),tag=b64(e.tag,16);
  const dec=crypto.createDecipheriv('aes-256-gcm',k,nonce,{authTagLength:16});
  dec.setAAD(aad(e));dec.setAuthTag(tag);
  try{return Buffer.concat([dec.update(ciphertext),dec.final()]);}catch{throw Error('authentication_failed');}
}
// Review-only retention; never delete anything. Complete dependency inventory is required.
function retention(input){
  if(!input||input.fixtureOnly!==true||!clock(input.asOf)||!Array.isArray(input.objects)||input.objects.length>500)throw Error('invalid_inventory');
  const now=Date.parse(input.asOf),map=new Map(),held=new Map();
  for(const o of input.objects){
    if(!o||!id(o.id)||!clock(o.createdAt)||Date.parse(o.createdAt)>now||!kinds.includes(o.kind)||typeof o.verified!=='boolean'||
       typeof o.legalHold!=='boolean'||typeof o.restoreProtected!=='boolean'||!Array.isArray(o.dependencies)||o.dependencies.length>200||
       o.dependencies.some(x=>!id(x))||new Set(o.dependencies).size!==o.dependencies.length||map.has(o.id))throw Error('invalid_object');
    map.set(o.id,o);
  }
  const visiting=new Set(),done=new Set();
  function validate(i){
    if(!map.has(i))throw Error('missing_dependency');
    if(visiting.has(i))throw Error('dependency_cycle');if(done.has(i))return;
    visiting.add(i);for(const d of map.get(i).dependencies)validate(d);visiting.delete(i);done.add(i);
  }
  for(const i of map.keys())validate(i);
  function hold(i,why){
    if(held.has(i))return;
    held.set(i,why);for(const d of map.get(i).dependencies)hold(d,'dependency_of_retained');
  }
  const verified=[...map.values()].filter(o=>o.kind==='base'&&o.verified).sort((a,b)=>Date.parse(b.createdAt)-Date.parse(a.createdAt)||(a.id<b.id?-1:1));
  for(const o of map.values()){
    if(o.legalHold)hold(o.id,'legal_hold');
    else if(o.restoreProtected)hold(o.id,'restore_protected');
    else if(!o.verified)hold(o.id,'unverified');
    else if(now-Date.parse(o.createdAt)<=30*86400000)hold(o.id,'within_30_days');
  }
  for(const o of verified.slice(0,3))hold(o.id,'minimum_verified_bases');
  if(verified.length<3)for(const o of map.values())hold(o.id,'minimum_base_coverage_not_met');
  // A retained WAL may depend on a base and vice versa only through an acyclic dependency catalog.
  const retained=[...held].sort(([a],[b])=>a<b?-1:1).map(([id,reason])=>({id,reason}));
  const candidates=[...map.keys()].filter(i=>!held.has(i)).sort();
  return {status:'review_only',retained,candidates,deletionEnabled:false,productionValidated:false};
}
module.exports={seal,open,retention};
if(require.main===module){
  try{
    const mode=process.argv[2],m=JSON.parse(process.argv[3]),k=Buffer.from(process.env.FIXTURE_BACKUP_KEY||'','hex');
    if(!/^[a-f0-9]{64}$/.test(process.env.FIXTURE_BACKUP_KEY||''))throw Error('invalid_key');
    const data=fs.readFileSync(0);
    if(mode==='seal')process.stdout.write(JSON.stringify(seal(data,m,k)));
    else if(mode==='open')process.stdout.write(open(JSON.parse(data),m,k));
    else throw Error('invalid_operation');
  }catch(e){process.stderr.write('backup fixture rejected\n');process.exitCode=1;}
}
