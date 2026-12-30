'use strict';
const crypto=require('node:crypto');
const {open,seal}=require('./backup_envelope');
const DIGEST=/^sha256:[a-f0-9]{64}$/;
const ROLES=['security','operations'];
const CONTROLS=['credential_rotation','backup_key_recovery','connected_acceptance','rollback','least_privilege','tls','incident_response'];
const stable=v=>v===null||typeof v!=='object'?JSON.stringify(v):Array.isArray(v)?'['+v.map(stable).join(',')+']':'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+stable(v[k])).join(',')+'}';
function signedBytes(payload){return Buffer.from(stable(payload));}
function rotateEnvelope(envelope,oldMeta,newMeta,oldKey,newKey){
 if(oldMeta.keyId===newMeta.keyId||oldMeta.backupId!==newMeta.backupId||oldMeta.kind!==newMeta.kind||oldMeta.createdAt!==newMeta.createdAt)throw Error('rotation_scope_mismatch');
 if(Buffer.isBuffer(oldKey)&&Buffer.isBuffer(newKey)&&oldKey.equals(newKey))throw Error('rotation_key_not_changed');
 const plaintext=open(envelope,oldMeta,oldKey);
 try{return seal(plaintext,newMeta,newKey);}finally{plaintext.fill(0);}
}
function assess(payload,attestations,trust,asOf){
 const blockers=[];
 const need=(v,c)=>{if(!v)blockers.push(c);};
 try{
  need(payload.scope==='fixture_only','FIXTURE_SCOPE');
  need(DIGEST.test(payload.image)&&payload.scan.image===payload.image,'IMAGE_IDENTITY');
  need(/^\d{4}-\d{2}-\d{2}$/.test(payload.scan.date)&&Number.isFinite(Date.parse(payload.scan.date))&&new Date(payload.scan.date).toISOString().slice(0,10)===payload.scan.date,'SCAN_DATE');
  const age=(Date.parse(asOf)-Date.parse(payload.scan.date))/86400000;
  need(Number.isFinite(age)&&age>=0&&age<=1,'SCAN_FRESHNESS');
  need(payload.scan.complete===true&&payload.scan.classes?.length===2&&new Set(payload.scan.classes).size===2&&payload.scan.classes.includes('lang-pkgs')&&payload.scan.classes.includes('os-pkgs'),'SCAN_COVERAGE');
  const severities=['UNKNOWN','LOW','MEDIUM','HIGH','CRITICAL'],counts=Object.fromEntries(severities.map(x=>[x,0]));const seen=new Set();
  for(const f of payload.scan.findings){
   need(typeof f.id==='string'&&typeof f.package==='string'&&typeof f.installed==='string'&&severities.includes(f.severity),'FINDING_SCHEMA');
   const k=JSON.stringify([f.id,f.package,f.installed]);need(!seen.has(k),'DUPLICATE_FINDING');seen.add(k);
   if(Object.hasOwn(counts,f.severity))counts[f.severity]++;
  }
  need(stable(counts)===stable(payload.scan.counts)&&payload.scan.total===payload.scan.findings.length,'SCAN_RECONCILIATION');
  need(counts.HIGH===0&&counts.CRITICAL===0&&counts.UNKNOWN===0,'UNRESOLVED_SECURITY_FINDINGS');
  need(payload.native.image===payload.image&&payload.native.complete===true&&Number.isSafeInteger(payload.native.checks)&&payload.native.checks>0&&payload.native.passed===payload.native.checks,'NATIVE_ACCEPTANCE');
  need(Object.keys(payload.controls).sort().join(',')===[...CONTROLS].sort().join(','),'CONTROL_SET');
  for(const c of CONTROLS)need(payload.controls[c]?.verified===true&&DIGEST.test(payload.controls[c]?.evidenceDigest),'CONTROL:'+c);
  need(Array.isArray(attestations)&&attestations.length===2,'ATTESTATION_COUNT');
  need(trust.security&&trust.operations&&trust.security.export({type:'spki',format:'der'}).compare(trust.operations.export({type:'spki',format:'der'}))!==0,'INDEPENDENT_KEYS');
  for(const role of ROLES){
   const a=attestations.filter(x=>x.role===role);
   let valid=false;
   if(a.length===1&&typeof a[0].signature==='string'&&/^[A-Za-z0-9+/]+={0,2}$/.test(a[0].signature)){
    const sig=Buffer.from(a[0].signature,'base64');valid=sig.length===64&&sig.toString('base64')===a[0].signature&&trust[role]?.asymmetricKeyType==='ed25519'&&crypto.verify(null,signedBytes(payload),trust[role],sig);
   }
   need(valid,'SIGNATURE:'+role);
  }
 }catch{blockers.push('MALFORMED_EVIDENCE');}
 return {decision:blockers.length?'NO_GO':'FIXTURE_ELIGIBLE_FOR_MANUAL_REVIEW',blockers:[...new Set(blockers)],deploymentAuthorized:false,productionValidated:false};
}
module.exports={rotateEnvelope,assess,signedBytes,CONTROLS};
