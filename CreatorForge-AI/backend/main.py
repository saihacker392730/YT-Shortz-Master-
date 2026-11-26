import asyncio, base64, contextlib, hashlib, importlib.metadata, json, os, shutil, time, xml.etree.ElementTree as ET
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from . import db
from .db import connect, rows, uid, now, log, LANGUAGES, STAGES
from .paths import ROOT, DATA, OUTPUTS, within, tool
from .models import ProjectCreate, ScriptDocument, JobAction, Preferences, Strict
from .providers import codex, prompt, cache_result, ProviderError
from .queue_manager import manager

@contextlib.asynccontextmanager
async def lifespan(app):
    db.initialize(); db.recover(); manager.start()
    yield
    manager.close(); codex.close()

app=FastAPI(title='CreatorForge AI',version='0.1.0',lifespan=lifespan,docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])

@app.middleware('http')
async def local_security(request,call_next):
    if request.method in ['POST','PUT','PATCH','DELETE']:
        origin=request.headers.get('origin')
        if origin and origin not in ['http://127.0.0.1:8765','http://localhost:8765']:
            return PlainTextResponse('Origin rejected',403)
        if request.headers.get('content-type','').split(';')[0]!='application/json':
            return PlainTextResponse('JSON content type required',415)
        try: length=int(request.headers.get('content-length','0'))
        except ValueError: return PlainTextResponse('Invalid body size',400)
        if length>2_000_000: return PlainTextResponse('Request too large',413)
        body=bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body)>2_000_000: return PlainTextResponse('Request too large',413)
        request._body=bytes(body)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; media-src 'self'; connect-src 'self'; frame-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    return response

def get_project(project_id):
    result=rows('SELECT * FROM content_projects WHERE id=?',(project_id,))
    if not result: raise HTTPException(404,'Project not found')
    return result[0]

def get_job(job_id):
    result=rows('SELECT * FROM render_jobs WHERE id=?',(job_id,))
    if not result: raise HTTPException(404,'Job not found')
    return result[0]

def budget_summary():
    from tools.budget import status
    data=status()
    return {k:v for k,v in data.items() if k!='entries'} | {'download_count':len(data['entries'])}

@app.get('/api/health')
def health(): return {'status':'ok','application':'CreatorForge AI','phase':1,'database':bool(rows('SELECT version FROM schema_migrations')),'instance':os.environ.get('CREATORFORGE_INSTANCE')}

@app.post('/api/control/stop')
def stop_service(request:Request):
    import secrets, threading
    expected=os.environ.get('CREATORFORGE_CONTROL_TOKEN')
    if not expected or not secrets.compare_digest(request.headers.get('X-CreatorForge-Control',''),expected): raise HTTPException(403,'Controller authentication required')
    if not getattr(app.state,'server',None): raise HTTPException(503,'Controller unavailable')
    def stop(): app.state.server.should_exit=True
    threading.Timer(.3,stop).start()
    return {'stopping':True}

@app.get('/api/registry')
def registry():
    return {'categories':rows('SELECT * FROM content_categories ORDER BY CAST(id AS INTEGER)'), 'languages':LANGUAGES,'stages':STAGES,
      'templates':rows('SELECT * FROM animation_templates'),'caption_templates':rows('SELECT * FROM caption_templates')}

@app.get('/api/overview')
def overview():
    channels=rows('SELECT * FROM channels'); jobs=rows('SELECT * FROM render_jobs ORDER BY created_at DESC')
    disk=shutil.disk_usage(DATA)
    return {'channels':channels,'projects':rows('SELECT p.*,c.name category FROM content_projects p JOIN content_categories c ON p.category_id=c.id ORDER BY created_at DESC'),
      'jobs':jobs,'metrics':{'connected_channels':sum(c['connection_status']=='connected' for c in channels),
        'subscribers':sum(c['subscribers'] for c in channels),'views':sum(c['views'] for c in channels),'videos':sum(c['video_count'] for c in channels),
        'generated_videos':sum(j['kind']=='final' and j['state']=='completed' for j in jobs),
        'pending_reviews':sum(j['stage']=='awaiting_review' for j in jobs), 'completed_renders':sum(j['state']=='completed' for j in jobs),
        'failed_jobs':sum(j['state']=='failed' for j in jobs),'upload_status':'Not connected — phase 2',
        'disk_free_bytes':disk.free,'disk_total_bytes':disk.total}, 'budget':budget_summary(),'provider_mode':'manual_desktop'}

@app.get('/api/projects')
def projects(): return rows('SELECT * FROM content_projects ORDER BY created_at DESC')

@app.post('/api/projects',status_code=201)
def create_project(data:ProjectCreate):
    created=[]
    with connect() as conn:
        for i in range(data.options.count):
            pid=uid(); stamp=now(); options=data.options.model_dump(); options['count']=1
            title=data.title if data.options.count==1 else f'{data.title} · {i+1}'
            conn.execute('INSERT INTO content_projects(id,category_id,title,options,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',
                (pid,data.category_id,title,json.dumps(options),'awaiting_script',stamp,stamp))
            jid=uid(); conn.execute('INSERT INTO render_jobs(id,project_id,created_at,updated_at) VALUES(?,?,?,?)',(jid,pid,stamp,stamp))
            created.append({'id':pid,'title':title,'job_id':jid})
    for item in created: log(item['job_id'],'Project saved. Export a prompt and import validated Codex JSON to continue. No AI connection assumed.')
    return {'projects':created}

@app.get('/api/projects/{project_id}')
def project(project_id:str):
    p=get_project(project_id); p['options']=json.loads(p['options'])
    scripts=rows('SELECT document FROM scripts WHERE project_id=?',(project_id,))
    p['script']=json.loads(scripts[0]['document']) if scripts else None
    p['assets']=rows('SELECT id,relative_path,kind FROM media_assets WHERE project_id=?',(project_id,))
    return p

@app.get('/api/projects/{project_id}/prompt',response_class=PlainTextResponse)
def project_prompt(project_id:str): return prompt(get_project(project_id))

@app.post('/api/projects/{project_id}/script')
def import_script(project_id:str,document:ScriptDocument):
    project=get_project(project_id); duration=json.loads(project['options'])['duration']
    if abs(sum(s.duration for s in document.scenes)-duration)>0.1: raise HTTPException(422,'Scene durations must add up to the project duration')
    content=document.model_dump_json(); key=hashlib.sha256(content.encode()).hexdigest(); sid=uid()
    with connect() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute("SELECT id FROM render_jobs WHERE project_id=? AND state='running'",(project_id,)).fetchone(): raise HTTPException(409,'Cancel active render before changing the script')
        conn.execute('DELETE FROM scripts WHERE project_id=?',(project_id,))
        conn.execute('INSERT INTO scripts VALUES(?,?,?,?,?)',(sid,project_id,content,key,now()))
        start=0
        for i,scene in enumerate(document.scenes):
            conn.execute('INSERT INTO scenes VALUES(?,?,?,?,?,?)',(uid(),sid,i,start,scene.duration,scene.model_dump_json())); start+=scene.duration
        conn.execute('DELETE FROM characters WHERE project_id=?',(project_id,))
        for ch in document.characters: conn.execute('INSERT INTO characters VALUES(?,?,?,?)',(uid(),project_id,ch.name,ch.specification))
        conn.execute("UPDATE content_projects SET status='queued',updated_at=? WHERE id=?",(now(),project_id))
        # Only first pending preview uses this version; no automatic final renders.
        conn.execute("UPDATE render_jobs SET error=NULL,progress=0 WHERE project_id=? AND state='pending'",(project_id,))
        conn.execute('INSERT OR REPLACE INTO ai_cache VALUES(?,?,?)',(key,content,now()))
        conn.execute('INSERT OR REPLACE INTO ai_cache VALUES(?,?,?)',(hashlib.sha256(prompt(project).encode()).hexdigest(),content,now()))
    return {'validated':True,'scene_count':len(document.scenes),'cache_key':key,'message':'Validated text imported; trusted local template will render the preview.'}

class AssetImport(Strict):
    filename: str=Field(max_length=120,min_length=1)
    content_base64: str=Field(max_length=800_000)
    license: str=Field(min_length=1,max_length=1000)

@app.post('/api/projects/{project_id}/assets')
def import_asset(project_id:str,asset:AssetImport):
    get_project(project_id)
    try: content=base64.b64decode(asset.content_base64,validate=True)
    except ValueError: raise HTTPException(422,'Invalid base64')
    suffix=Path(asset.filename).suffix.lower()
    if suffix not in ['.svg','.png','.jpg','.jpeg']: raise HTTPException(422,'Only SVG, PNG and JPEG assets accepted in phase 1')
    if suffix=='.svg':
        try:
            if b'<!' in content: raise ValueError()
            tree=ET.fromstring(content)
            allowed={'svg','g','path','rect','circle','ellipse','line','polyline','polygon','text','tspan','defs','linearGradient','radialGradient','stop','clipPath'}
            for element in tree.iter():
                if element.tag.split('}')[-1] not in allowed: raise ValueError()
                for k,v in element.attrib.items():
                    if k.lower().startswith('on') or 'href' in k.lower() or any(t in v.lower() for t in ['url(','javascript:','http:','https:','file:','data:']): raise ValueError()
        except (ET.ParseError,ValueError): raise HTTPException(422,'Active content or external references rejected in SVG')
    elif suffix=='.png' and not content.startswith(b'\x89PNG\r\n\x1a\n'): raise HTTPException(422,'Invalid PNG')
    elif suffix in ['.jpg','.jpeg'] and not content.startswith(b'\xff\xd8\xff'): raise HTTPException(422,'Invalid JPEG')
    aid=uid(); relative=f'{project_id}/{aid}{suffix}'; dest=within(ROOT/'projects',relative); dest.parent.mkdir(exist_ok=True); dest.write_bytes(content)
    with connect() as conn:
        lid=uid(); conn.execute('INSERT INTO asset_licenses VALUES(?,?,?,?)',(lid,'User supplied',None,asset.license))
        conn.execute('INSERT INTO media_assets VALUES(?,?,?,?,?)',(aid,project_id,relative,suffix[1:],lid))
    return {'id':aid,'stored':True,'message':'Stored safely for later asset composition; phase 1 cards use script text.'}

@app.get('/api/jobs')
def jobs(): return rows('SELECT j.*,p.title FROM render_jobs j JOIN content_projects p ON j.project_id=p.id ORDER BY j.created_at DESC')

@app.get('/api/jobs/{job_id}/logs')
def job_logs(job_id:str):
    get_job(job_id); return rows('SELECT message,created_at FROM activity_logs WHERE job_id=? ORDER BY created_at',(job_id,))

@app.post('/api/jobs/{job_id}/action')
def job_action(job_id:str,action:JobAction):
    with connect() as conn:
        conn.execute('BEGIN IMMEDIATE'); found=conn.execute('SELECT * FROM render_jobs WHERE id=?',(job_id,)).fetchone()
        if not found: raise HTTPException(404,'Job not found')
        job=dict(found); act=action.action; state=job['state']
        if act=='cancel':
            if state=='completed': raise HTTPException(409,'Completed renders cannot be cancelled')
            conn.execute("UPDATE render_jobs SET state='cancelled',stage='cancelled',updated_at=? WHERE id=?",(now(),job_id))
        elif act=='pause':
            if state not in ['running','pending']: raise HTTPException(409,'Only queued/running jobs can pause')
            if state=='pending': conn.execute("UPDATE render_jobs SET state='paused',pause_requested=1 WHERE id=?",(job_id,))
            else: conn.execute('UPDATE render_jobs SET pause_requested=1 WHERE id=?',(job_id,))
        elif act in ['resume','retry']:
            if state not in ['paused','failed','cancelled']: raise HTTPException(409,'Job cannot be resumed or retried in this state')
            conn.execute("UPDATE render_jobs SET state='pending',stage='pending',pause_requested=0,progress=0,error=NULL,output_path=NULL,updated_at=? WHERE id=?",(now(),job_id))
        elif act=='approve':
            if job['stage']!='awaiting_review' or state!='completed': raise HTTPException(409,'A completed preview must be reviewed first')
            conn.execute('INSERT INTO review_records VALUES(?,?,?,?,?,?)',(uid(),job['project_id'],job_id,'approved','Approved locally by user',now()))
            conn.execute("UPDATE render_jobs SET stage='completed' WHERE id=?",(job_id,))
        elif act=='render_final':
            if not conn.execute("SELECT id FROM review_records WHERE job_id=? AND decision='approved'",(job_id,)).fetchone(): raise HTTPException(409,'Approve this preview before requesting a final render')
            jid=uid(); conn.execute("INSERT INTO render_jobs(id,project_id,kind,created_at,updated_at) VALUES(?,?,'final',?,?)",(jid,job['project_id'],now(),now()))
    log(job_id,'User requested: '+act+('. Running render finishes before a compatible pause.' if act=='pause' else ''))
    return {'ok':True}

@app.get('/api/outputs/{filename}')
def output(filename:str):
    try: file=within(OUTPUTS,filename)
    except ValueError: raise HTTPException(400,'Invalid path')
    if file.suffix!='.mp4' or not rows('SELECT id FROM render_jobs WHERE output_path=? AND state=\'completed\'',(filename,)): raise HTTPException(404,'Output not found')
    if not file.exists(): raise HTTPException(404,'Output file missing')
    return FileResponse(file,media_type='video/mp4',filename=filename)

@app.get('/api/events')
async def events(request:Request):
    async def stream():
        while not await request.is_disconnected():
            yield 'event: queue\ndata: '+json.dumps(jobs())+'\n\n'
            await asyncio.sleep(1)
    return StreamingResponse(stream(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@app.get('/api/provider')
def provider(): return {'mode':'manual_desktop','generation_connected':False,'manual_available':True,'official_executable_found':bool(shutil.which('codex')),'runtime_generation':'Gated pending verified Windows isolation'}

@app.post('/api/provider/test')
def provider_test():
    try: return codex.status()
    except (ProviderError,OSError) as e: return {'authenticated':False,'generation_connected':False,'manual_available':True,'mode':'manual_desktop','error':str(e)}

@app.post('/api/provider/sign-in')
def provider_sign_in():
    try: return codex.sign_in()
    except (ProviderError,OSError) as e: raise HTTPException(503,str(e))

class LoginCancel(Strict):
    login_id: str=Field(max_length=200,min_length=1)

@app.post('/api/provider/cancel')
def provider_cancel(data:LoginCancel):
    try: return codex.cancel_login(data.login_id)
    except ProviderError as e: raise HTTPException(503,str(e))

@app.get('/api/provider/models')
def models():
    try: return codex.models()
    except (ProviderError,OSError) as e: return {'data':[],'error':str(e)}

@app.get('/api/settings')
def settings():
    result=rows("SELECT value FROM application_settings WHERE key='theme'")
    return {'theme':json.loads(result[0]['value']) if result else 'dark','concurrent_renders':1,'preview':'720p','final':'1080p','storage':'Relative project paths; CREATORFORGE_DATA_DIR / CREATORFORGE_OUTPUT_DIR environment overrides'}

@app.post('/api/settings')
def save_settings(data:Preferences):
    with connect() as conn: conn.execute('INSERT OR REPLACE INTO application_settings VALUES(?,?)',('theme',json.dumps(data.theme)))
    return {'ok':True}

@app.get('/api/diagnostics')
def diagnostics():
    smoke=ROOT/'docs/hyperframes-smoke.json'
    inventory=json.loads((ROOT/'DEPENDENCY_INVENTORY.json').read_text()) if (ROOT/'DEPENDENCY_INVENTORY.json').exists() else {}
    return {'database':'SQLite / WAL / foreign keys enabled','schema_version':rows('SELECT version FROM schema_migrations'),
      'ffmpeg':bool(tool('ffmpeg')),'ffprobe':bool(tool('ffprobe')),'cpu_fallback':True,'concurrent_renders':1,
      'hyperframes':json.loads(smoke.read_text()) if smoke.exists() else {'passed':False,'blocker':'Installation or smoke test not yet complete'},
      'budget':budget_summary(),'resource_audit':{'complete':bool(inventory),'models':inventory.get('models',[])},
      'runtime_network':{'AI':'Prompt/result JSON estimate: 10–200 KB per video; Codex Desktop context/transport not measured here; separate from setup',
       'research':'0 in Phase 1; future estimate 50–500 KB per fetched page',
       'asset_generation':'Disabled; no models or remote assets fetched',
       'uploads':'0 in Phase 1; future MP4 upload approximately output file size plus protocol overhead'},
      'security':['Loopback only','No credential imports','No generated code execution','No publishing in phase 1','Same-origin JSON mutations','Validated text/asset imports']}

dist=ROOT/'frontend/dist'
if dist.exists(): app.mount('/',StaticFiles(directory=dist,html=True),name='frontend')
else:
    @app.get('/')
    def missing_frontend(): return PlainTextResponse('Frontend not built. Run the documented build command.',status_code=503)
