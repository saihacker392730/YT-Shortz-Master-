import contextlib, json, sqlite3, time, uuid
from .paths import DB, ROOT

CATEGORIES=['Animated Fruits and Vegetables','Animated Animal Adventures','Animated Funny Stories','Haunted and Mystery Stories',"Children’s Stories and Rhymes",'Amazing Facts','History and Civilization Stories','Moral Stories','Riddles and Quizzes','What If Scenarios','Technology and AI Explainers','Motivational Stories','Custom Category']
LANGUAGES=[{'code':c,'name':n,'native':v} for c,n,v in [('en','English','English'),('hi','Hindi','हिन्दी'),('mr','Marathi','मराठी'),('es','Spanish','Español'),('fr','French','Français'),('de','German','Deutsch')]]
STAGES=['pending','researching','generating_ideas','generating_script','generating_storyboard','preparing_assets','generating_voiceover','preparing_captions','rendering_preview','awaiting_review','rendering_final_video','ready_to_export','uploading','completed','failed','cancelled']

def uid(): return str(uuid.uuid4())
def now(): return time.time()

@contextlib.contextmanager
def connect():
    db=sqlite3.connect(DB,timeout=20); db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON'); db.execute('PRAGMA busy_timeout=20000')
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback(); raise
    finally: db.close()

def rows(sql,args=()):
    with connect() as db: return [dict(r) for r in db.execute(sql,args)]

def log(job_id,message):
    with connect() as db: db.execute('INSERT INTO activity_logs(id,job_id,message,created_at) VALUES(?,?,?,?)',(uid(),job_id,message,now()))

def initialize():
    with connect() as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript((ROOT/'backend/migrations/001_initial.sql').read_text())
        db.executemany('INSERT OR IGNORE INTO content_categories(id,name) VALUES(?,?)',[(str(i+1),c) for i,c in enumerate(CATEGORIES)])
        for table,name,description in [('animation_templates','kinetic-cards','Original title and scene cards with deterministic motion'),('caption_templates','clean','High contrast centered captions')]:
            db.execute(f'INSERT OR IGNORE INTO {table}(id,name,definition) VALUES(?,?,?)',(name,name,json.dumps({'description':description})))
        db.execute('INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(1,?)',(now(),))
        inventory=ROOT/'DEPENDENCIES.lock.json'
        if inventory.exists():
            for package in json.loads(inventory.read_text()).get('packages',[]):
                db.execute('INSERT OR REPLACE INTO dependency_inventory VALUES(?,?,?,?,?)',(package['path'],package['name'],package['version'],package['url'],str(package.get('license','unverified'))))
        ledger=ROOT/'DOWNLOAD_BUDGET.json'
        if ledger.exists():
            for index,entry in enumerate(json.loads(ledger.read_text()).get('entries',[])):
                db.execute('INSERT OR REPLACE INTO download_budget VALUES(?,?,?,?,?)',(str(index),entry['url'],entry['estimated_bytes'],entry['actual_bytes'],entry['state']))

def recover():
    with connect() as db:
        interrupted=[r['id'] for r in db.execute("SELECT id FROM render_jobs WHERE state='running'")]
        db.execute("UPDATE render_jobs SET state='paused', stage='pending', progress=0, error='Interrupted by restart; resume to retry safely', updated_at=? WHERE state='running'",(now(),))
    for jid in interrupted: log(jid,'Restart recovery: interrupted work paused; no fabricated completion.')
