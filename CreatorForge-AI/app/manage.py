"""Windows launch/stop controller. No shell scripts, package install, or network setup."""
import argparse, json, os, secrets, socket, subprocess, sys, time, urllib.error, urllib.request, webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'runtime/python-libs')]
META=ROOT/'data/server.json'
URL='http://127.0.0.1:8765'

def health(attempts=1):
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(URL+'/api/health',timeout=2) as r: return json.load(r)
        except (OSError,ValueError):
            if attempt<attempts-1:time.sleep(.3)
    return None

def read_meta():
    try: return json.loads(META.read_text())
    except (OSError,ValueError): return {}

def start(open_browser=True):
    current=health(3); metadata=read_meta()
    if current:
        if current.get('application')!='CreatorForge AI' or current.get('instance')!=metadata.get('instance'): raise RuntimeError('Port 8765 belongs to another service. No process was changed.')
        print('CreatorForge AI already running: '+URL)
    else:
        with socket.socket() as s:
            try: s.bind(('127.0.0.1',8765))
            except OSError: raise RuntimeError('Port 8765 is occupied. No process was changed.')
        if not (ROOT/'frontend/dist/index.html').exists(): raise RuntimeError('Frontend build missing. See README setup instructions.')
        import fastapi, uvicorn, pydantic
        token=secrets.token_urlsafe(32); instance=secrets.token_hex(16)
        env=os.environ.copy(); env.update(CREATORFORGE_CONTROL_TOKEN=token,CREATORFORGE_INSTANCE=instance,
            PYTHONPATH=os.pathsep.join([str(ROOT/'runtime/python-libs'),str(ROOT)]),PYTHONDONTWRITEBYTECODE='1')
        (ROOT/'logs').mkdir(exist_ok=True); (ROOT/'data').mkdir(exist_ok=True)
        with (ROOT/'logs/server.log').open('a',encoding='utf-8') as output:
            proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'serve'],cwd=ROOT,env=env,
                stdin=subprocess.DEVNULL,stdout=output,stderr=output,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        META.write_text(json.dumps({'pid':proc.pid,'instance':instance,'control_token':token}),encoding='utf-8')
        deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            state=health()
            if state and state.get('instance')==instance: break
            if proc.poll() is not None: raise RuntimeError('Application failed to start. Check logs/server.log.')
            time.sleep(.3)
        else: raise RuntimeError('Startup timed out. Check logs/server.log before trying again.')
        print('CreatorForge AI launched: '+URL)
    if open_browser: webbrowser.open(URL)

def stop():
    state=health(5); metadata=read_meta()
    if not state:
        if metadata:raise RuntimeError('Saved service identity exists but loopback health is unavailable. No process was changed; retry or inspect logs/server.log.')
        print('CreatorForge AI is not running.'); return
    if state.get('application')!='CreatorForge AI' or state.get('instance')!=metadata.get('instance') or not metadata.get('control_token'): raise RuntimeError('Service identity could not be verified. No process was changed.')
    request=urllib.request.Request(URL+'/api/control/stop',data=b'{}',headers={'Content-Type':'application/json','X-CreatorForge-Control':metadata['control_token']},method='POST')
    with urllib.request.urlopen(request,timeout=5) as response: response.read()
    deadline=time.monotonic()+25
    while time.monotonic()<deadline:
        if not health(): META.unlink(missing_ok=True); print('CreatorForge AI stopped safely.'); return
        time.sleep(.3)
    raise RuntimeError('Shutdown still in progress; inspect logs/server.log. No unrelated process was killed.')

def serve():
    import uvicorn
    from backend.main import app
    config=uvicorn.Config(app,host='127.0.0.1',port=8765,log_level='info',access_log=False,timeout_graceful_shutdown=15)
    server=uvicorn.Server(config); app.state.server=server
    server.run()

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['start','stop','serve']); p.add_argument('--no-browser',action='store_true'); args=p.parse_args()
    try:
        if args.action=='start': start(not args.no_browser)
        elif args.action=='stop': stop()
        else: serve()
    except Exception as e: print('CreatorForge: '+str(e),file=sys.stderr); sys.exit(1)
