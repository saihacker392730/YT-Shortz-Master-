import os, subprocess, sys, threading
from .db import connect, now, log
from .paths import ROOT

class QueueManager:
    def __init__(self): self.stop_event=threading.Event(); self.process=None; self.thread=None
    def start(self):
        self.thread=threading.Thread(target=self.run,daemon=True); self.thread.start()
    def run(self):
        while not self.stop_event.wait(0.5):
            if self.process and self.process.poll() is None: continue
            self.process=None
            with connect() as db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute("SELECT j.id FROM render_jobs j JOIN scripts s ON s.project_id=j.project_id WHERE j.state='pending' AND j.pause_requested=0 ORDER BY j.created_at LIMIT 1").fetchone()
                if not row: continue
                jid=row['id']; db.execute("UPDATE render_jobs SET state='running',updated_at=? WHERE id=?",(now(),jid))
            env=os.environ.copy(); env['PYTHONPATH']=str(ROOT/'runtime/python-libs')+os.pathsep+str(ROOT)
            try:
                with (ROOT/'logs'/('worker-'+jid+'.log')).open('a',encoding='utf-8') as output:
                    self.process=subprocess.Popen([sys.executable,'-m','backend.worker',jid],cwd=ROOT,env=env,
                        stdout=output,stderr=output,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                # A worker dying without updating its record must not strand the queue.
                while self.process.poll() is None and not self.stop_event.wait(0.25): pass
                if not self.stop_event.is_set():
                    with connect() as db: db.execute("UPDATE render_jobs SET state='failed',stage='failed',error='Worker exited unexpectedly; retry available',updated_at=? WHERE id=? AND state='running'",(now(),jid))
            except OSError:
                with connect() as db: db.execute("UPDATE render_jobs SET state='failed',stage='failed',error='Worker could not start' WHERE id=?",(jid,))
    def close(self):
        self.stop_event.set()
        if self.process and self.process.poll() is None:
            # Let the renderer observe cancellation and kill its owned encoder.
            with connect() as db:
                interrupted=[r['id'] for r in db.execute("SELECT id FROM render_jobs WHERE state='running'")]
                db.execute("UPDATE render_jobs SET state='cancelled',stage='cancelled' WHERE state='running'")
            try: self.process.wait(timeout=10)
            except subprocess.TimeoutExpired: self.process.terminate()
            with connect() as db:
                for jid in interrupted:
                    db.execute("UPDATE render_jobs SET state='paused',stage='pending',progress=0,error='Paused for shutdown; resume to restart stage safely' WHERE id=?",(jid,))
        if self.thread: self.thread.join(timeout=3)

manager=QueueManager()
