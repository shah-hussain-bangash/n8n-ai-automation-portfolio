// Registry metadata and declared dependency-range assessment. Never installs or executes package code.
const fs=require('node:fs'),crypto=require('node:crypto');
const semver=require(process.env.SEMVER_MODULE||'semver');
const FIXED={domutils:'4.1.0',parse5:'8.1.1'};
const SECTIONS=['dependencies','optionalDependencies','peerDependencies'];
function must(v,m){if(!v)throw Error(m);}
function rangeAccepts(version,range){return typeof range==='string'&&!!semver.validRange(range)&&semver.satisfies(version,range);}
function enginesAccept(version,metadata){return !metadata.engines?.node||rangeAccepts(version,metadata.engines.node);}
function integrityValid(metadata){return /^sha(512|384|256)-[A-Za-z0-9+/=]+$/.test(metadata.dist?.integrity||'');}
function directRanges(metadata,name){return SECTIONS.flatMap(s=>Object.hasOwn(metadata[s]||{},name)?[metadata[s][name]]:[]);}
function assessParent(edge,child,fixed,registry,nodeVersion){
  const current=registry.versions?.[edge.version];
  must(current,'Installed parent missing from registry: '+edge.package+'@'+edge.version);
  const direct=rangeAccepts(fixed,edge.range);
  const installedRangeMatches=directRanges(current,child).includes(edge.range);
  const options=[];
  for(const [version,meta] of Object.entries(registry.versions||{})){
    if(!semver.valid(version)||semver.prerelease(version)||semver.lt(version,edge.version)||meta.deprecated)continue;
    const ranges=directRanges(meta,child);
    if(!ranges.length||!ranges.every(r=>rangeAccepts(fixed,r)))continue;
    const ancestors=edge.ancestors||[];
    const compatible=ancestors.length>0&&ancestors.every(a=>rangeAccepts(version,a.range));
    const nodeCompatible=enginesAccept(nodeVersion,meta);
    options.push({version,declaredRanges:ranges,ancestorsAccept:compatible,nodeCompatible,integrityPresent:integrityValid(meta)});
  }
  options.sort((a,b)=>semver.compare(a.version,b.version));
  const eligible=options.filter(o=>o.ancestorsAccept&&o.nodeCompatible&&o.integrityPresent);
  return {package:edge.package,installed:edge.version,section:edge.section,declaredRange:edge.range,
    manifest:edge.manifest,ancestorCount:(edge.ancestors||[]).length,ancestors:edge.ancestors||[],
    directFixedVersionAllowed:direct,installedRangeMatchesRegistry:installedRangeMatches,
    supportingParentVersions:options.length,eligibleParentVersions:eligible.length,
    firstSupporting:options[0]||null,latestSupporting:options.at(-1)||null,
    firstEligible:eligible[0]||null,latestEligible:eligible.at(-1)||null,
    decision:!installedRangeMatches?'REVIEW_MANIFEST_MISMATCH':direct?'REVIEW_DIRECT_DECLARED_RANGE':eligible.length?'REVIEW_PARENT_CANDIDATE':'BLOCKED_PARENT_RANGE_OR_METADATA'};
}
async function getRegistry(name){
  // Name is taken only from package manifests; URL host is fixed and redirects forbidden.
  must(/^(@[a-z0-9_.-]+\/)?[a-z0-9_.-]+$/i.test(name),'invalid package name');
  const url='https://registry.npmjs.org/'+encodeURIComponent(name);
  const response=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(45000),headers:{accept:'application/vnd.npm.install-v1+json'}});
  must(response.ok,'registry metadata lookup failed: '+name+' '+response.status);
  const raw=await response.text(),doc=JSON.parse(raw);
  must(doc.name===name&&doc.versions&&typeof doc.versions==='object','registry mismatch');
  return {doc,sha256:crypto.createHash('sha256').update(raw).digest('hex')};
}
async function main(){
  const trace=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const source=JSON.parse(fs.readFileSync('docs/evidence/2026-12-30/n8n-fresh-dependency-release-gate.json','utf8'));
  const base=source.scan.upstream_digest;
  must(base==='n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9','unexpected upstream digest');
  const found=trace.affected;
  const expected=new Set(source.scan.restricted.severe_findings.map(x=>x.package+'@'+x.installed));
  must(found.length&&found.every(x=>expected.has(x.package+'@'+x.version))&&[...expected].every(k=>found.some(x=>x.package+'@'+x.version===k)),'trace does not reconcile with affected scan tuples');
  const names=[...new Set([...Object.keys(FIXED),...found.flatMap(x=>x.parents.map(p=>p.package))])];
  const data=new Map();
  for(const name of names)data.set(name,await getRegistry(name));
  const fixedVersions=Object.entries(FIXED).map(([name,version])=>{
    const meta=data.get(name).doc.versions[version];
    must(meta&&meta.name===name&&meta.version===version,'advisory fixed version not found');
    return {name,version,integrityPresent:integrityValid(meta),nodeCompatible:enginesAccept(trace.nodeVersion,meta),deprecated:!!meta.deprecated};
  });
  const rows=found.map(x=>({package:x.package,installed:x.version,manifest:x.manifest,fixed:FIXED[x.package],
     parents:x.parents.map(p=>assessParent(p,x.package,FIXED[x.package],data.get(p.package).doc,trace.nodeVersion))}));
  const edges=rows.flatMap(x=>x.parents);
  const summary={scope:'installed parser dependency compatibility and live registry metadata assessment',base,observedAt:new Date().toISOString(),
    nodeVersion:trace.nodeVersion,manifestCount:trace.manifestCount,registryPackages:names.length,
    registryMetadataDigests:Object.fromEntries([...data].map(([k,v])=>[k,v.sha256])),
    affectedPhysicalManifests:rows.length,declaredParentEdges:edges.length,
    directFixedAllowed:edges.filter(e=>e.directFixedVersionAllowed).length,
    edgesWithEligibleParentCandidate:edges.filter(e=>e.firstEligible).length,
    registryRangeMismatches:edges.filter(e=>!e.installedRangeMatchesRegistry).length,
    fixedVersions,rows,decision:'NO_GO',remediationVerified:false,productionChanges:false,productionAcceptance:false,
    limitations:'Registry metadata only; no tarball integrity verification, package installation, lockfile rebuild, runtime compatibility, new image scan, vulnerability closure or deployment. Parent candidates require full upstream dependency graph review.'};
  fs.writeFileSync(process.argv[3],JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary,null,2));
}
module.exports={rangeAccepts,enginesAccept,integrityValid,assessParent};
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
