"""Vendor only reviewed text references; no repository clones, installers or telemetry."""
import hashlib,json
from pathlib import Path
from budget import ROOT,fetch

FILES=[
 ('heygen-com/hyperframes','skills/hyperframes/SKILL.md','hyperframes/SKILL.md'),
 ('heygen-com/hyperframes','skills/hyperframes/references/format.md','hyperframes/references/format.md'),
 ('heygen-com/hyperframes','skills/hyperframes/references/runtimes.md','hyperframes/references/runtimes.md'),
 ('heygen-com/hyperframes','skills/hyperframes/references/motion.md','hyperframes/references/motion.md'),
 ('heygen-com/hyperframes','LICENSE','hyperframes/LICENSE'),
 ('cloudai-x/threejs-skills','skills/threejs-fundamentals/SKILL.md','threejs-fundamentals/SKILL.md'),
 ('cloudai-x/threejs-skills','LICENSE','threejs-fundamentals/LICENSE'),
]

if __name__=='__main__':
    manifest=[]
    for repo,source,target in FILES:
        url=f'https://raw.githubusercontent.com/{repo}/main/{source}'
        path=ROOT/'skills'/target;path.parent.mkdir(parents=True,exist_ok=True)
        try:
            body=fetch(url,path,purpose='reviewed skill text',max_bytes=100_000)
            manifest.append({'source':url,'local':target,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'activation':'reference-only; not auto-discovered'})
            print('Saved',target)
        except Exception as error:manifest.append({'source':url,'error':str(error)});print('Skipped',target,str(error))
    (ROOT/'skills/manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
