"""Meaningful isolated integration tests. No account auth, internet, or production DB."""
import base64, importlib, json, os, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
test_root=tempfile.TemporaryDirectory(prefix='creatorforge-tests-')
os.environ['CREATORFORGE_DATA_DIR']=str(Path(test_root.name)/'data')
os.environ['CREATORFORGE_OUTPUT_DIR']=str(Path(test_root.name)/'outputs')
os.environ['CREATORFORGE_RENDERER']='ffmpeg' # Real CPU fallback has its own repeatable integration suite; HyperFrames tested separately.
from fastapi.testclient import TestClient
from backend.main import app
from backend import db
from backend.models import ScriptDocument
from backend.paths import within,OUTPUTS,tool
from backend.providers import retry_transient,ProviderError
from backend.queue_manager import manager
from tools import budget

def script(duration=3):
    return {'schema_version':'1.0','title':'Original integration test','description':'A handcrafted integration test, no AI call.',
      'scenes':[{'title':'Imagine','caption':'An original idea','duration':duration/2,'visual':'Violet card','narration':''},
                {'title':'Create','caption':'Made locally','duration':duration/2,'visual':'Closing card','narration':''}]}

class PhaseOne(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=TestClient(app); cls.client=cls.context.__enter__()
    @classmethod
    def tearDownClass(cls):
        cls.context.__exit__(None,None,None)
        test_root.cleanup()

    def create(self,duration=3):
        result=self.client.post('/api/projects',json={'title':'Integration original story','options':{'duration':duration,'fps':24}})
        self.assertEqual(result.status_code,201,result.text)
        return result.json()['projects'][0]

    def test_01_schema_and_empty_channels(self):
        self.assertTrue(self.client.get('/api/health').json()['database'])
        with db.connect() as conn:
            self.assertEqual(conn.execute('PRAGMA foreign_keys').fetchone()[0],1)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM schema_migrations').fetchone()[0],1)
        db.initialize()
        overview=self.client.get('/api/overview').json()
        self.assertEqual(overview['channels'],[]);self.assertEqual(overview['metrics']['subscribers'],0)
        self.assertEqual(len(self.client.get('/api/registry').json()['categories']),13)

    def test_02_save_reload_and_prompt(self):
        project=self.create()
        self.assertEqual(self.client.get('/api/projects/'+project['id']).json()['options']['duration'],3)
        response=self.client.get('/api/projects/'+project['id']+'/prompt')
        self.assertIn('Schema:',response.text);self.assertIn('3 seconds',response.text)
        self.assertFalse(self.client.get('/api/provider').json()['generation_connected'])
        self.assertTrue(self.client.get('/api/provider').json()['manual_available'])

    def test_03_input_and_import_validation(self):
        for data in [{'title':' '},{'title':'x','options':{'duration':181,'format':'short'}},{'title':'x','options':{'language':'unknown'}},{'title':'x','options':{'count':100}}]:
            self.assertEqual(self.client.post('/api/projects',json=data).status_code,422)
        p=self.create(); path='/api/projects/'+p['id']+'/script'
        self.assertEqual(self.client.post(path,json=script(6)).status_code,422)
        bad=script();bad['html']='<script>fetch("file://credentials")</script>'
        self.assertEqual(self.client.post(path,json=bad).status_code,422)
        bad=script();bad['scenes'][0]['duration']=-1
        self.assertEqual(self.client.post(path,json=bad).status_code,422)

    def test_04_queue_pause_cancel_retry_persistence(self):
        p=self.create(); jid=p['job_id'];path='/api/jobs/'+jid+'/action'
        self.assertEqual(self.client.post(path,json={'action':'pause'}).status_code,200)
        self.assertEqual(db.rows('SELECT state FROM render_jobs WHERE id=?',(jid,))[0]['state'],'paused')
        self.client.post(path,json={'action':'resume'})
        self.client.post(path,json={'action':'cancel'})
        self.assertEqual(db.rows('SELECT state FROM render_jobs WHERE id=?',(jid,))[0]['state'],'cancelled')
        self.client.post(path,json={'action':'retry'})
        # A fresh sqlite connection is used for every operation; data survives connection lifetimes.
        self.assertEqual(db.rows('SELECT state FROM render_jobs WHERE id=?',(jid,))[0]['state'],'pending')
        db.recover();self.assertEqual(db.rows('SELECT state FROM render_jobs WHERE id=?',(jid,))[0]['state'],'pending')

    def test_05_restart_recovery(self):
        p=self.create();jid=p['job_id']
        with db.connect() as conn:conn.execute("UPDATE render_jobs SET state='running',stage='rendering_preview' WHERE id=?",(jid,))
        db.recover();job=db.rows('SELECT * FROM render_jobs WHERE id=?',(jid,))[0]
        self.assertEqual(job['state'],'paused');self.assertIn('restart',job['error'])

    def test_06_security_boundaries(self):
        self.assertEqual(self.client.post('/api/projects',json={'title':'No'},headers={'Origin':'https://attacker.example'}).status_code,403)
        self.assertEqual(self.client.get('/api/health',headers={'host':'attacker.example'}).status_code,400)
        self.assertEqual(self.client.post('/api/projects',content='title=No',headers={'content-type':'application/x-www-form-urlencoded'}).status_code,415)
        self.assertEqual(self.client.post('/api/control/stop',json={}).status_code,403)
        self.assertEqual(self.client.post('/api/projects',content=b'x'*2_000_001,headers={'content-type':'application/json'}).status_code,413)
        for path in ['../secret','C:/Windows/System32/secret','nested/../../secret']:
            with self.assertRaises(ValueError):within(OUTPUTS,path)
        self.assertEqual(self.client.get('/api/outputs/not-owned.mp4').status_code,404)
        self.assertIn("frame-src 'none'",self.client.get('/api/health').headers['content-security-policy'])

    def test_07_svg_assets_reject_active_content(self):
        p=self.create();path='/api/projects/'+p['id']+'/assets'
        def submit(svg):return self.client.post(path,json={'filename':'../../test.svg','content_base64':base64.b64encode(svg.encode()).decode(),'license':'Original test drawing'})
        self.assertEqual(submit('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>').status_code,422)
        self.assertEqual(submit('<svg><rect onclick="attack()"/></svg>').status_code,422)
        self.assertEqual(submit('<!DOCTYPE svg><svg/>').status_code,422)
        result=submit('<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>')
        self.assertEqual(result.status_code,200,result.text)
        asset=db.rows('SELECT relative_path FROM media_assets WHERE id=?',(result.json()['id'],))[0]
        self.assertNotIn('..',asset['relative_path'])

    def test_08_budget_limits_and_cache(self):
        original_root,original_ledger=budget.ROOT,budget.LEDGER
        with tempfile.TemporaryDirectory() as t:
            budget.ROOT=Path(t);(budget.ROOT/'cache').mkdir();budget.LEDGER=Path(t)/'ledger.json'
            try:
                data=budget.initial();data['transferred_bytes']=600_000_000;budget.save(data)
                class Response:
                    headers={'Content-Length':'10'}
                    def __enter__(self):return self
                    def __exit__(self,*a):pass
                from unittest.mock import patch
                with patch('urllib.request.urlopen',return_value=Response()):
                    with self.assertRaisesRegex(RuntimeError,'Insufficient'):budget.fetch('https://example.invalid/resource')
                self.assertEqual(budget.status()['transferred_bytes'],600_000_000)
                Response.headers={}
                with patch('urllib.request.urlopen',return_value=Response()):
                    with self.assertRaisesRegex(RuntimeError,'Unknown'):budget.fetch('https://example.invalid/unknown')
                self.assertEqual(budget.status()['reserved_bytes'],0)
            finally:budget.ROOT, budget.LEDGER=original_root,original_ledger

    def test_09_cpu_render_manual_roundtrip_and_review(self):
        p=self.create();path='/api/projects/'+p['id']+'/script'
        result=self.client.post(path,json=script());self.assertEqual(result.status_code,200,result.text)
        deadline=time.monotonic()+90;job=None
        while time.monotonic()<deadline:
            job=db.rows('SELECT * FROM render_jobs WHERE id=?',(p['job_id'],))[0]
            if job['state'] in ['completed','failed']:break
            time.sleep(.2)
        self.assertEqual(job['state'],'completed',{'job':job,'logs':db.rows('SELECT message FROM activity_logs WHERE job_id=?',(p['job_id'],))})
        self.assertEqual(job['progress'],100);self.assertEqual(job['stage'],'awaiting_review')
        output=OUTPUTS/job['output_path'];self.assertGreater(output.stat().st_size,1000)
        probe=subprocess.run([tool('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(output)],capture_output=True,text=True,check=True)
        metadata=json.loads(probe.stdout);stream=metadata['streams'][0]
        self.assertEqual((stream['width'],stream['height']),(720,1280));self.assertAlmostEqual(float(metadata['format']['duration']),3,delta=.1)
        self.assertEqual(self.client.get('/api/outputs/'+job['output_path']).status_code,200)
        action='/api/jobs/'+p['job_id']+'/action'
        self.assertEqual(self.client.post(action,json={'action':'render_final'}).status_code,409)
        self.assertEqual(self.client.post(action,json={'action':'approve'}).status_code,200)
        self.assertEqual(self.client.post(action,json={'action':'render_final'}).status_code,200)
        # Final must also complete through the same persistent worker.
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            final=db.rows("SELECT * FROM render_jobs WHERE project_id=? AND kind='final'",(p['id'],))[0]
            if final['state'] in ['completed','failed']:break
            time.sleep(.2)
        self.assertEqual(final['state'],'completed',final)
        self.assertEqual(final['stage'],'ready_to_export')
        metadata=json.loads(subprocess.check_output([tool('ffprobe'),'-v','error','-show_streams','-of','json',str(OUTPUTS/final['output_path'])],text=True))
        self.assertEqual((metadata['streams'][0]['width'],metadata['streams'][0]['height']),(1080,1920))

    def test_10_retry_and_cancellation(self):
        flag=threading.Event();flag.set()
        with self.assertRaisesRegex(ProviderError,'cancelled'):retry_transient(lambda:True,flag)
        self.assertEqual(retry_transient(lambda:'cached or result',threading.Event()),'cached or result')

if __name__=='__main__':unittest.main(verbosity=2)
