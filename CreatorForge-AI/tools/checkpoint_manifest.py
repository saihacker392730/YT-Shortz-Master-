"""Source-only checkpoint packaging. Excludes runtime, private data and binary artifacts."""
import hashlib,json,re,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
EXCLUDED={'node_modules','runtime','cache','data','logs','projects','outputs','__pycache__','.git','.agents','.codex','.hyperframes','public','dist'}
TEXT={'.py','.md','.json','.ts','.tsx','.css','.html','.mjs','.bat','.txt','.sql'}
def files():
    out=[]
    for directory,dirs,names in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in EXCLUDED and d!='assets']
        for name in names:
            p=Path(directory)/name;rel=p.relative_to(ROOT)
            if p.name not in ['.gitignore','.npmrc','LICENSE','LICENSE-MIT','LICENSE-APACHE','NOTICE','COPYING','OFL'] and p.suffix not in TEXT:continue
            if p.name in ['local.json','server.json'] or p.name.startswith('.env'):continue
            content=p.read_text(encoding='utf-8-sig')
            if any(re.search(pattern,content) for pattern in [r'ghp_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{40,}',r'sk-(?:proj-)?[A-Za-z0-9_-]{30,}',r'AKIA[A-Z0-9]{16}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']):raise RuntimeError('Potential secret in '+str(rel))
            out.append({'path':str(rel).replace('\\','/'),'mode':'100644','type':'blob','content':content})
    return sorted(out,key=lambda x:x['path'])

def batches():
    batches=[];batch=[];size=0
    for item in files():
        length=len(json.dumps(item,ensure_ascii=False).encode())
        if batch and size+length>55_000:batches.append(batch);batch=[];size=0
        batch.append(item);size+=length
    if batch:batches.append(batch)
    return batches

if __name__=='__main__':
    if '--freeze' in sys.argv:
        data=json.dumps(files(),ensure_ascii=True);(ROOT/'CreatorForge-AI/cache/phase1-source.json').write_text(data,encoding='ascii')
        print(json.dumps({'characters':len(data),'chunks':(len(data)+29999)//30000}))
    elif '--chunk' in sys.argv:
        data=(ROOT/'CreatorForge-AI/cache/phase1-source.json').read_text(encoding='ascii');index=int(sys.argv[-1]);print(data[index*30000:(index+1)*30000])
    elif len(sys.argv)>1:print(json.dumps(batches()[int(sys.argv[1])],ensure_ascii=True))
    else:
        all_files=files();print(json.dumps({'files':len(all_files),'bytes':sum(len(i['content'].encode()) for i in all_files),'batches':len(batches()),'secret_scan':'passed','paths':[i['path'] for i in all_files]},indent=2))
