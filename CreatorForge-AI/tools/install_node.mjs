// Resolve with npm's own semver implementation; direct budgeted downloads, no hooks.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {createRequire} from 'node:module';
const root=path.resolve(import.meta.dirname,'..');
const npmRequire=createRequire(path.join(root,'runtime/npm/package/package.json'));
const pick=npmRequire('npm-pick-manifest');
const semver=npmRequire('semver');
const manifest=JSON.parse(fs.readFileSync(path.join(root,'package.json'),'utf8'));
const lockPath=path.join(root,'DEPENDENCIES.lock.json');
const lock=fs.existsSync(lockPath)?JSON.parse(fs.readFileSync(lockPath,'utf8')):{version:1,platform:'win32-x64',scripts_executed:false,packages:[]};
const previous=new Map(lock.packages.map(p=>[p.path,p]));
const installed=new Map();
const platformOptional=new Set(['@esbuild/win32-x64','@rollup/rollup-win32-x64-msvc']);
const python=process.env.CREATORFORGE_SETUP_PYTHON||'python';
function bridge(...args){return execFileSync(python,[path.join(root,'tools/fetch_resource.py'),...args],{cwd:root,encoding:'utf8',maxBuffer:2e6,windowsHide:true}).trim();}
function meta(name,range){
 const exact=semver.valid(range);const url='https://registry.npmjs.org/'+encodeURIComponent(name)+(exact?'/'+exact:'');
 const body=JSON.parse(fs.readFileSync(bridge('metadata',url),'utf8'));
 return exact?body:pick(body,range,{defaultTag:'latest'});
}
async function install(name,range,parent=root){
 let target=path.join(root,'node_modules',name);
 const existing=installed.get(target);
 if(existing&&semver.satisfies(existing.version,range,{includePrerelease:true}))return;
 if(existing){target=path.join(parent,'node_modules',name);if(installed.has(target))return;}
 const pkg=meta(name,range);
 if(pkg.os&&!pkg.os.includes('win32')&&!pkg.os.includes('!linux'))return;
 installed.set(target,pkg);console.log('Installing',name,pkg.version);
 const relative=path.relative(root,target).replaceAll('\\','/');
 if(previous.get(relative)?.version!==pkg.version||!fs.existsSync(path.join(target,'package.json')))bridge('package',pkg.dist.tarball,target,pkg.dist.integrity||('sha1-'+Buffer.from(pkg.dist.shasum,'hex').toString('base64')));
 const record={name,version:pkg.version,path:relative,url:pkg.dist.tarball,integrity:pkg.dist.integrity,license:pkg.license||'SEE PACKAGE LICENSE'};
 const old=lock.packages.findIndex(p=>p.path===relative);if(old<0)lock.packages.push(record);else lock.packages[old]=record;
 fs.writeFileSync(lockPath,JSON.stringify(lock,null,2));
 for(const [dep,r] of Object.entries(pkg.dependencies||{}))await install(dep,r,target);
 for(const [dep,r] of Object.entries(pkg.optionalDependencies||{}))if(platformOptional.has(dep))await install(dep,r,target);
}
for(const [name,range] of Object.entries({...manifest.dependencies,...manifest.devDependencies}))await install(name,range);
console.log('Installed',lock.packages.length,'packages with zero post-install scripts.');
