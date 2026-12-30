// Read-only inventory of physical installed manifests and immediate ancestor constraints.
const fs=require('node:fs'),path=require('node:path');
const root='/usr/local/lib/node_modules';
const target=new Map([['domutils',new Set(['2.8.0','3.2.2'])],['parse5',new Set(['7.3.0'])]]);
const manifests=[],seen=new Set();
function collect(dir){
  const entries=fs.readdirSync(dir,{withFileTypes:true});
  if(entries.some(e=>e.name==='package.json'&&e.isFile())){
    const real=fs.realpathSync(path.join(dir,'package.json'));
    let pkg;try{pkg=JSON.parse(fs.readFileSync(real,'utf8'));}catch{pkg=null;}
    if(pkg?.name&&pkg?.version&&!seen.has(real)){manifests.push({dir,pkg,real});seen.add(real);}
  }
  for(const e of entries) if(e.isDirectory()&&!['.git','test','tests','docs','examples','coverage'].includes(e.name)) collect(path.join(dir,e.name));
}
collect(root);
function resolveManifest(from,name){
  for(let current=from;current.startsWith(root);current=path.dirname(current)){
    try{return fs.realpathSync(path.join(current,'node_modules',name,'package.json'));}catch{}
    if(current===root)break;
  }
  return null;
}
const byReal=new Map(manifests.map(m=>[m.real,m]));
const sections=['dependencies','optionalDependencies','peerDependencies'];
function parents(item){
  const rows=[];
  for(const m of manifests){
    for(const section of sections){
      const range=m.pkg[section]?.[item.pkg.name];
      if(typeof range==='string'&&resolveManifest(m.dir,item.pkg.name)===item.real){
        rows.push({package:m.pkg.name,version:m.pkg.version,range,section,manifest:m.real});
      }
    }
  }
  return rows;
}
const affected=manifests.filter(m=>target.get(m.pkg.name)?.has(m.pkg.version)).map(item=>{
  const direct=parents(item).map(p=>({...p,ancestors:parents(byReal.get(p.manifest))}));
  if(!direct.length)throw Error('No resolved parent for '+item.pkg.name+'@'+item.pkg.version);
  return {package:item.pkg.name,version:item.pkg.version,manifest:item.real,parents:direct};
});
for(const [name,versions] of target)for(const version of versions)if(!affected.some(f=>f.package===name&&f.version===version))throw Error('Missing affected installed package');
console.log(JSON.stringify({scope:'read-only installed parser manifest and ancestor constraints',nodeVersion:process.version,manifestCount:manifests.length,affected,productionChanges:false},null,2));
