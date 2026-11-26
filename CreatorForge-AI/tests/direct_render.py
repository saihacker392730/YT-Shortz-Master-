import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
from backend import db
from backend.main import create_project,import_script
from backend.models import ProjectCreate,ScriptDocument
from backend.renderers import render_job
db.initialize()
p=create_project(ProjectCreate(title='Original direct render diagnostic',options={'duration':3}))['projects'][0]
import_script(p['id'],ScriptDocument(title='Original direct render diagnostic',scenes=[{'title':'Imagine','caption':'A spark of an idea','duration':3}]))
with db.connect() as c:c.execute("UPDATE render_jobs SET state='running' WHERE id=?",(p['job_id'],))
print('Rendering',p,flush=True)
render_job(p['job_id'])
print(db.rows('SELECT * FROM render_jobs WHERE id=?',(p['job_id'],)),flush=True)
