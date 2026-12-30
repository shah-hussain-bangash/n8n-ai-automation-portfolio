// Read-only manifest inventory inside exact official image; no package code loaded.
const fs = require('node:fs');
const path = require('node:path');
const root = '/usr/local/lib/node_modules';
const target = new Map([['domutils',new Set(['2.8.0','3.2.2'])],['parse5',new Set(['7.3.0'])],['promzard',new Set(['3.0.1'])]]);
const manifests = [];
const seen = new Set();
function collect(dir) {
  let entries;
  try { entries = fs.readdirSync(dir, {withFileTypes:true}); } catch { return; }
  if (entries.some(e=>e.name==='package.json' && e.isFile())) {
    try {
      const file=path.join(dir,'package.json'), real=fs.realpathSync(file), pkg=JSON.parse(fs.readFileSync(file,'utf8'));
      if (pkg.name && pkg.version && !seen.has(real)) { manifests.push({dir,pkg,real}); seen.add(real); }
    } catch {}
  }
  for (const e of entries) {
    if (!e.isDirectory() || ['.git','test','tests','docs','examples','coverage'].includes(e.name)) continue;
    collect(path.join(dir,e.name));
  }
}
collect(root);
function resolveManifest(from, name) {
  let current=from;
  for (;current.startsWith(root);current=path.dirname(current)) {
    try { return fs.realpathSync(path.join(current,'node_modules',name,'package.json')); } catch {}
    if (current===root) break;
  }
  return null;
}
const findings=[];
for (const item of manifests.filter(m=>target.get(m.pkg.name)?.has(m.pkg.version))) {
  const parents=[];
  for (const m of manifests) {
    const spec=m.pkg.dependencies?.[item.pkg.name] ?? m.pkg.optionalDependencies?.[item.pkg.name] ?? m.pkg.peerDependencies?.[item.pkg.name];
    if (spec && resolveManifest(m.dir,item.pkg.name)===item.real) parents.push({package:m.pkg.name,version:m.pkg.version,declared_range:spec,manifest:m.real});
  }
  findings.push({package:item.pkg.name,version:item.pkg.version,manifest:item.real,immediate_declared_parents:parents});
}
for (const [name,versions] of target) for (const version of versions) {
  if (!findings.some(f=>f.package===name&&f.version===version)) throw Error('Missing expected package '+name+'@'+version);
}
console.log(JSON.stringify({scope:'installed package manifests and resolved immediate declared parents, not runtime reachability',image:'n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9',manifest_count:manifests.length,findings,production_acceptance:false},null,2));
