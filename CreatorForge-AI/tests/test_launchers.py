"""Real Windows BAT lifecycle and durable-queue check; leaves the application running."""
import json,os,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
URL='http://127.0.0.1:8765'

def request(path,body=None):
    req=urllib.request.Request(URL+'/api'+path,data=json.dumps(body).encode() if body is not None else None,
        headers={'Content-Type':'application/json'} if body is not None else {})
    with urllib.request.urlopen(req,timeout=8) as r:return json.load(r)

def launcher(name,*args):
    result=subprocess.run([os.environ.get('COMSPEC','cmd.exe'),'/d','/c',name,*args],cwd=ROOT,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=55)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    print(result.stdout.strip(),flush=True)

def run():
    launcher('START_CREATORFORGE.bat','--no-browser')
    health=request('/health');assert health['database'];instance=health['instance']
    created=request('/projects',{'title':'Phase 1 · restart persistence check','options':{'duration':3}})['projects'][0]
    launcher('STOP_CREATORFORGE.bat')
    try:request('/health')
    except (OSError,ValueError):pass
    else:raise AssertionError('Shutdown launcher did not stop the service')
    launcher('START_CREATORFORGE.bat','--no-browser')
    assert request('/health')['instance']!=instance,'Restart must create a new service instance'
    assert request('/projects/'+created['id'])['title']=='Phase 1 · restart persistence check'
    assert any(j['id']==created['job_id'] and j['state']=='pending' for j in request('/jobs'))
    launcher('START_CREATORFORGE.bat','--no-browser') # idempotence: verifies instance before reusing port
    report={'passed':True,'startup_bat':True,'shutdown_bat':True,'restart_queue_persistence':True,'idempotent_start':True,'url':URL,'left_running':True}
    (ROOT/'docs/launcher-test.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':run()
