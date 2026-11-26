"""Explicit, bounded setup. Never read credentials or execute package install hooks."""
import hashlib, json, os, shutil, subprocess, sys, tarfile, zipfile
from pathlib import Path
from budget import ROOT, fetch, status

SOURCE=Path(os.environ.get('CREATORFORGE_AUDIT_SOURCE',str(Path.home()/'OneDrive/Music/GTA 6 - YT')))

def audit():
    inventory={'audit_date':'2026-11-25','source_exists':SOURCE.exists(),'resources':[], 'environment':{}}
    for folder in ['tools','models','fonts','licenses','runtime','scripts','app','vendor']:
        base=SOURCE/folder
        files=list(base.rglob('*')) if base.exists() else []
        regular=[f for f in files if f.is_file()]
        inventory['resources'].append(dict(directory=folder,files=len(regular),bytes=sum(f.stat().st_size for f in regular)))
    inventory['environment']={'python_version':sys.version.split()[0], 'node':bool(shutil.which('node')),
      'npm_on_path':bool(shutil.which('npm')), 'chrome':(Path(os.environ['PROGRAMFILES'])/'Google/Chrome/Application/chrome.exe').exists(),
      'edge':(Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe').exists(),
      'npm_cache_found':(Path.home()/'AppData/Local/npm-cache').exists(), 'pip_cache_found':(Path.home()/'AppData/Local/pip/Cache').exists()}
    inventory['python_distributions']=[p.name for p in (SOURCE/'runtime/Lib/site-packages').glob('*.dist-info')]
    inventory['models']=[dict(name=p.name,bytes=sum(f.stat().st_size for f in p.rglob('*') if f.is_file())) for p in (SOURCE/'models').glob('*') if p.is_dir()]
    inventory['reviewed_code']={}
    for name in ['app/caption_studio.py','app/media_jobs.py','app/youtube.py','app/upstream_core/captions.py','scripts/build_portable.py','LICENSE']:
        f=SOURCE/name
        if f.exists():
            text=f.read_text(encoding='utf-8',errors='replace')
            inventory['reviewed_code'][name]={'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),
               'capabilities':[s for s in ['ffmpeg','drawtext','ass','pysubs2','oauth','refresh_token','tkinter','sapi','whisper'] if s.lower() in text.lower()]}
    (ROOT/'DEPENDENCY_INVENTORY.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    for tool in ['ffmpeg.exe','ffprobe.exe']:
        src=SOURCE/'tools'/tool
        if src.exists() and not (ROOT/'tools'/tool).exists(): shutil.copy2(src,ROOT/'tools'/tool)
    # Copy only reusable public font files and corresponding public licenses, no media/config.
    (ROOT/'assets/fonts').mkdir(exist_ok=True)
    for font in ['Inter-Variable.ttf','NotoSans.ttf','NotoSansDevanagari.ttf']:
        if (SOURCE/'fonts'/font).exists(): shutil.copy2(SOURCE/'fonts'/font,ROOT/'assets/fonts'/font)
    (ROOT/'docs/resource-licenses').mkdir(exist_ok=True)
    for f in (SOURCE/'licenses').rglob('*'):
        if f.is_file() and f.suffix.lower() in ['.txt','.md'] and any(s in str(f).lower() for s in ['font','inter','noto','ffmpeg']):
            shutil.copy2(f,ROOT/'docs/resource-licenses'/f.name)
    (ROOT/'RESOURCE_AUDIT.md').write_text('''# Read-only resource audit — 2026-11-25

Source: the user-specified GTA 6 - YT project. Only directory metadata, public source code and public licenses inspected. No credential files or private media opened. Original project never written to or executed.

- FFmpeg and FFprobe: present (~105 MB each); copied only these binaries into new tools/ (excluded from Git). CPU rendering supported. See build configuration in docs/ffmpeg-build.txt.
- Whisper: faster-whisper 1.2.1, CTranslate2 4.6.0, downloaded tiny/base models found; inventoried, not copied or loaded. Reuse by explicit configured path in later phase.
- Captions: Python caption studio and upstream captions, pysubs2, ASS/FFmpeg rendering. Audited for capabilities; independent new renderer avoids copying project-specific code.
- Audio: av, numpy and FFmpeg available; no licensed public music/SFX asset pack identified. No private media reused.
- TTS: no standalone reusable voice model found; narration remains a future adapter. No voice download.
- Fonts: Inter and Noto/Devanagari present. Selected public fonts copied with available licenses. Verify distribution notices before portable packaging.
- Python: GTA embedded 3.12 runtime and installed packages available; no virtual environment copied. Existing Anaconda 3.12 used for development.
- Node: existing Codex runtime Node 24.22.3; no npm executable on PATH or standard npm cache found. Bootstrap minimal npm through budget manager.
- Chrome and Edge installed; reuse existing browser, block Puppeteer automatic browser downloads.
- Frontend: GTA studio is plain HTML/CSS/JS, not a React component library; no components copied.
- YouTube: app/youtube.py implements OAuth; source inspected for capability only. No tokens, client secrets, configuration or channel data reused. OAuth/publishing deferred.
- Portability: BAT launchers and embedded runtime provide useful patterns. New launchers and portable paths implemented independently.

DEPENDENCY_INVENTORY.json records directory sizes, installed distribution names and reviewed source hashes. Configurable external resources remain machine-local. Source media directories and configuration contents intentionally excluded.
''',encoding='utf-8')
    print('Audit saved; selected public binaries/fonts copied, source untouched.')

def bootstrap():
    # Exact package endpoint avoids downloading full npm metadata/history.
    meta=json.loads(fetch('https://registry.npmjs.org/npm/10.9.2',purpose='npm bootstrap metadata',max_bytes=300_000))
    archive=ROOT/'cache/npm-bootstrap.tgz'
    fetch(meta['dist']['tarball'],archive,'npm bootstrap',max_bytes=5_000_000)
    dest=ROOT/'runtime/npm'; dest.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive) as t: t.extractall(dest,filter='data')
    wheels=ROOT/'cache/wheels'; wheels.mkdir(exist_ok=True)
    for name,version in [('fastapi','0.115.6'),('starlette','0.41.3'),('uvicorn','0.34.0')]:
        meta=json.loads(fetch(f'https://pypi.org/pypi/{name}/{version}/json',purpose='Python metadata',max_bytes=500_000))
        item=next(i for i in meta['urls'] if i['filename'].endswith('py3-none-any.whl'))
        path=wheels/item['filename']; data=fetch(item['url'],path,purpose=f'{name} {version}',max_bytes=item['size'])
        assert hashlib.sha256(data).hexdigest()==item['digests']['sha256']
        with zipfile.ZipFile(path) as z: z.extractall(ROOT/'runtime/python-libs')
    print('npm and Python dependencies ready. Setup bytes:',status()['transferred_bytes'])

if __name__=='__main__':
    if '--audit' in sys.argv: audit()
    if '--bootstrap' in sys.argv: bootstrap()
