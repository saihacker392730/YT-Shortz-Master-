"""Real trusted project adapter test; no AI call or new download."""
import json,os,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
tmp=tempfile.TemporaryDirectory(prefix='creatorforge-hf-test-')
os.environ['CREATORFORGE_DATA_DIR']=str(Path(tmp.name)/'data');os.environ['CREATORFORGE_OUTPUT_DIR']=str(Path(tmp.name)/'outputs')
from backend import db
from backend.main import create_project,import_script
from backend.models import ProjectCreate,ScriptDocument
from backend.renderers import render_job
db.initialize()
p=create_project(ProjectCreate(title='Trusted HyperFrames project smoke',options={'duration':3,'fps':24}))['projects'][0]
import_script(p['id'],ScriptDocument(title='Trusted project',scenes=[{'title':'First','caption':'Original stories start here','duration':1.5},{'title':'Second','caption':'A trusted local composition','duration':1.5}]))
with db.connect() as conn:conn.execute("UPDATE render_jobs SET state='running' WHERE id=?",(p['job_id'],))
started=time.monotonic();render_job(p['job_id']);job=db.rows('SELECT * FROM render_jobs WHERE id=?',(p['job_id'],))[0]
report={'passed':job['state']=='completed' and job['engine']=='hyperframes','engine':job['engine'],'state':job['state'],'seconds':round(time.monotonic()-started,2),'error':job['error']}
(ROOT/'docs/hyperframes-project-test.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
assert report['passed'],db.rows('SELECT message FROM activity_logs WHERE job_id=?',(p['job_id'],))
tmp.cleanup()
