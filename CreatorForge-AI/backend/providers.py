"""Official app-server control surface; manual Desktop generation is the safe default."""
import hashlib, json, os, queue, shutil, subprocess, threading, time
from .db import rows, connect, now
from .models import ScriptDocument

class ProviderError(Exception): pass

def prompt(project):
    opts=json.loads(project['options']) if isinstance(project['options'],str) else project['options']
    return ('Create an original, age-appropriate video script and storyboard. Return ONLY JSON matching the schema below. '
      'Do not access credentials, use tools, download assets, publish, or execute code. '
      'All visual instructions must be descriptive text; the local app renders trusted templates. '
      f'Topic: {project["title"]}\nOptions: {json.dumps(opts,ensure_ascii=False)}\n'
      f'The sum of scene durations MUST equal {opts["duration"]} seconds. '
      'Respect the selected language. Include character specifications, scene directions, captions, metadata, thumbnail concept.\n'
      'Schema: '+json.dumps(ScriptDocument.model_json_schema(),ensure_ascii=False))

def cache_result(document):
    value=document.model_dump_json(); key=hashlib.sha256(value.encode()).hexdigest()
    with connect() as db: db.execute('INSERT OR REPLACE INTO ai_cache VALUES(?,?,?)',(key,value,now()))
    return key

class CodexAppServer:
    """No reading auth files. Codex manages sign-in with OS keyring outside portable data.

    Runtime generation deliberately gated until tool isolation is validated on Windows.
    No inference is performed by status/login/model control operations.
    """
    def __init__(self):
        self.process=None; self.pending={}; self.counter=0; self.guard=threading.RLock()
        self.login=None; self.error=None

    def start(self):
        if self.process and self.process.poll() is None: return
        binary=shutil.which('codex')
        if not binary: raise ProviderError('Official Codex executable unavailable; use manual Desktop mode.')
        auth_home=os.path.join(os.environ.get('LOCALAPPDATA',os.path.expanduser('~')), 'CreatorForgeAI','Codex')
        os.makedirs(auth_home,exist_ok=True)
        env=os.environ.copy(); env['CODEX_HOME']=auth_home
        # Force OS credential store, never plaintext portable auth. No user desktop config imported.
        self.process=subprocess.Popen([binary,'app-server','-c','cli_auth_credentials_store="keyring"'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        threading.Thread(target=self._reader,daemon=True).start()
        self.rpc('initialize',{'clientInfo':{'name':'creatorforge_ai','version':'0.1.0'},'capabilities':{}},15)
        self._write({'method':'initialized'})

    def _write(self,obj):
        with self.guard:
            if not self.process or self.process.poll() is not None: raise ProviderError('Codex app-server stopped')
            self.process.stdin.write(json.dumps(obj)+'\n'); self.process.stdin.flush()

    def _reader(self):
        try:
            for line in self.process.stdout:
                try: msg=json.loads(line)
                except ValueError: continue
                if 'id' in msg and msg['id'] in self.pending: self.pending[msg['id']].put(msg)
                elif msg.get('method')=='account/login/completed': self.login=msg.get('params')
                elif 'id' in msg and 'method' in msg:
                    self._write({'id':msg['id'],'error':{'code':-32601,'message':'Tools and credential refresh callbacks disabled'}})
        except (OSError,ValueError): pass

    def rpc(self,method,params,timeout=10):
        with self.guard:
            self.counter+=1; rid=self.counter; pending=queue.Queue(); self.pending[rid]=pending
            self._write({'id':rid,'method':method,'params':params})
        try:
            result=pending.get(timeout=timeout)
            if 'error' in result: raise ProviderError(result['error'].get('message','Codex request failed'))
            return result.get('result',{})
        except queue.Empty: raise ProviderError('Codex request timed out. Manual Desktop mode remains available.')
        finally: self.pending.pop(rid,None)

    def status(self):
        self.start(); result=self.rpc('account/read',{'refreshToken':False})
        account=result.get('account') or {}
        return {'provider':'codex_app_server','authenticated':account.get('type')=='chatgpt',
          'auth_type':account.get('type'),'plan':account.get('planType'), 'generation_connected':False,
          'mode':'manual_desktop','reason':'Runtime generation gated pending verified Windows tool isolation; use prompt export/import.'}

    def models(self):
        self.start(); return self.rpc('model/list',{'limit':50,'includeHidden':False})

    def sign_in(self):
        self.start(); result=self.rpc('account/login/start',{'type':'chatgpt'})
        self.login={'login_id':result.get('loginId')}
        return {'login_id':result.get('loginId'),'auth_url':result.get('authUrl'), 'storage':'OS keyring, outside portable project'}

    def cancel_login(self,login_id):
        self.start(); return self.rpc('account/login/cancel',{'loginId':login_id})

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try: self.process.wait(timeout=5)
            except subprocess.TimeoutExpired: self.process.kill()

def retry_transient(call,cancel,attempts=3):
    """Reserved for opt-in future runtime requests. Never retry quota/auth/validation errors."""
    for attempt in range(attempts):
        if cancel.is_set(): raise ProviderError('Request cancelled')
        try: return call()
        except (TimeoutError,ConnectionError):
            if attempt==attempts-1: raise
            if cancel.wait(2**attempt): raise ProviderError('Request cancelled')

codex=CodexAppServer()
