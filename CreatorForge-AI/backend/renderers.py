"""Only app-owned templates are executed. Imported HTML/JS is never run."""
import html, json, os, re, shutil, subprocess, tempfile, textwrap, queue, threading, time
from pathlib import Path
from .db import rows, connect, now, log
from .paths import ROOT, OUTPUTS, tool

class RenderCancelled(Exception): pass

def dimensions(options,kind):
    size=720 if kind=='preview' else (720 if options['resolution']=='720p' else 1080)
    return {'9:16':(size,round(size*16/9)),'16:9':(round(size*16/9),size),'1:1':(size,size)}[options['aspect']]

def ass_escape(text):
    # ASS override tags cannot be supplied by imported captions.
    return text.replace('\\','/').replace('{','(').replace('}',')').replace('\r','').replace('\n','\\N')

def timestamp(seconds):
    cs=round(seconds*100); return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def write_ass(scenes,path,width,height):
    size=round(width*0.057)
    header=f'''[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans,{size},&H00FFFFFF,&H00FFFFFF,&H001A1225,&H001A1225,0,0,0,0,100,100,0,0,1,2,0,5,{round(width*.12)},{round(width*.12)},40,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    start=0; lines=[]
    for scene in scenes:
        end=start+scene['duration']
        text=ass_escape(scene['caption'])
        lines.append(f'Dialogue: 0,{timestamp(start)},{timestamp(end)},Default,,0,0,0,,{{\\fad(180,180)\\move({width//2},{height//2+14},{width//2},{height//2},0,600)}}{text}')
        start=end
    path.write_text(header+'\n'.join(lines),encoding='utf-8')

def progress(job_id,ratio):
    with connect() as db:
        row=db.execute('SELECT state FROM render_jobs WHERE id=?',(job_id,)).fetchone()
        if not row or row['state']=='cancelled': raise RenderCancelled()
        db.execute('UPDATE render_jobs SET progress=?,updated_at=? WHERE id=?',(round(min(99,ratio*100),1),now(),job_id))

class FFmpegRenderer:
    name='ffmpeg'
    def render(self,job,project,document):
        ffmpeg=tool('ffmpeg')
        if not ffmpeg: raise RuntimeError('FFmpeg not installed; configure tools/ffmpeg.exe')
        options=json.loads(project['options']); width,height=dimensions(options,job['kind'])
        duration=sum(s['duration'] for s in document['scenes']); fps=options['fps']
        with tempfile.TemporaryDirectory(prefix='creatorforge-') as tmp:
            log(job['id'],'Preparing local temporary captions and licensed fonts.')
            directory=Path(tmp); write_ass(document['scenes'],directory/'captions.ass',width,height)
            # ASCII, local temporary working directory: paths are never interpolated from user input.
            fonts=directory/'fonts'; shutil.copytree(ROOT/'assets/fonts',fonts)
            out=directory/'render.mp4'
            color={'violet':'0x161022','blue':'0x0c2036','warm':'0x302014'}[options['color_theme']]
            filters=f"drawbox=x=iw*0.1:y=ih*0.25:w=iw*0.8:h=5:color=0x9072ff:t=fill,ass=filename=captions.ass:fontsdir=fonts"
            cmd=[ffmpeg,'-hide_banner','-loglevel','error','-nostdin','-y','-f','lavfi','-i',f'color=c={color}:s={width}x{height}:r={fps}',
                 '-t',str(duration),'-vf',filters,'-c:v','libx264','-preset','ultrafast' if job['kind']=='preview' else 'veryfast',
                 '-threads','2','-pix_fmt','yuv420p','-movflags','+faststart','-progress','pipe:1','-nostats',str(out)]
            with (directory/'stderr.log').open('w',encoding='utf-8') as err:
                log(job['id'],'Starting FFmpeg encoder.')
                proc=subprocess.Popen(cmd,cwd=directory,stdout=subprocess.PIPE,stderr=err,text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                try:
                    for line in proc.stdout:
                        if line.startswith('out_time_us='):
                            value=line.strip().split('=',1)[1]
                            if value.isdigit(): progress(job['id'],int(value)/1_000_000/duration)
                    code=proc.wait(timeout=30)
                    if code: raise RuntimeError('FFmpeg failed: '+(directory/'stderr.log').read_text()[-1800:])
                    progress(job['id'],1)
                finally:
                    if proc.poll() is None: proc.kill(); proc.wait()
            filename=job['id']+'.mp4'; shutil.copy2(out,OUTPUTS/filename)
            return filename

class HyperFramesRenderer:
    name='hyperframes'
    def available(self):
        report=ROOT/'docs/hyperframes-smoke.json'
        return report.exists() and json.loads(report.read_text()).get('passed',False)
    def render(self,job,project,document):
        if not self.available():raise RuntimeError('HyperFrames smoke has not passed on this computer')
        options=json.loads(project['options']);width,height=dimensions(options,job['kind'])
        duration=sum(s['duration'] for s in document['scenes'])
        browser=next((p for p in [Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe',Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'] if p.exists()),None)
        if not browser:raise RuntimeError('No existing browser; automatic downloads disabled')
        with tempfile.TemporaryDirectory(prefix='creatorforge-hf-') as tmp:
            directory=Path(tmp);assets=directory/'assets';assets.mkdir()
            shutil.copytree(ROOT/'assets/fonts',assets/'fonts')
            shutil.copy2(ROOT/'node_modules/gsap/dist/gsap.min.js',assets/'gsap.min.js')
            # Imported content appears only as escaped text nodes. All executable code is app-owned.
            scenes=[];tweens=[];start=0
            for index,scene in enumerate(document['scenes']):
                end=start+scene['duration'];ident=f'scene-{index}'
                scenes.append(f'<div id="{ident}" class="clip" data-start="{start}" data-duration="{scene["duration"]}" data-track-index="0"><div class="caption">{html.escape(scene["caption"])}</div></div>')
                fade=min(.3,scene['duration']/4)
                tweens.extend([f'tl.fromTo("#{ident} .caption",{{opacity:0,y:20}},{{opacity:1,y:0,duration:{fade}}},{start});',
                               f'tl.to("#{ident} .caption",{{opacity:0,duration:{fade}}},{end-fade});'])
                start=end
            color={'violet':'#161022','blue':'#0c2036','warm':'#302014'}[options['color_theme']]
            page=f'''<!doctype html><html><head><meta charset="utf-8"><title>CreatorForge trusted cards</title><style>
@font-face{{font-family:CreatorNoto;src:url('assets/fonts/NotoSans.ttf')}}
@font-face{{font-family:CreatorDeva;src:url('assets/fonts/NotoSansDevanagari.ttf')}}
*{{box-sizing:border-box}}html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:{color}}}
#root{{position:relative;width:{width}px;height:{height}px;font-family:CreatorNoto,CreatorDeva,sans-serif;color:#fff;background:{color}}}
.clip{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:12%}}
.caption{{font-size:{round(width*.057)}px;line-height:1.4;text-align:center;overflow-wrap:anywhere}}
.accent{{position:absolute;left:10%;top:25%;width:80%;height:5px;background:#a284ff}}
</style></head><body><div id="root" data-composition-id="main" data-start="0" data-duration="{duration}" data-width="{width}" data-height="{height}" data-fps="{options['fps']}"><div class="accent"></div>{''.join(scenes)}</div>
<script src="assets/gsap.min.js"></script><script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});{''.join(tweens)}window.__timelines.main=tl;</script></body></html>'''
            (directory/'index.html').write_text(page,encoding='utf-8')
            # Do not pass arbitrary parent environment secrets to the renderer or Chrome.
            keep=['PATH','SYSTEMROOT','WINDIR','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432','APPDATA','LOCALAPPDATA','USERPROFILE','TEMP','TMP','COMSPEC','PATHEXT','NUMBER_OF_PROCESSORS']
            env={k:os.environ[k] for k in keep if k in os.environ}
            env.update(HYPERFRAMES_BROWSER_PATH=str(browser),HYPERFRAMES_FFMPEG_PATH=tool('ffmpeg'),HYPERFRAMES_FFPROBE_PATH=tool('ffprobe'),
                HYPERFRAMES_NO_TELEMETRY='1',DO_NOT_TRACK='1',HYPERFRAMES_CHROME_SANDBOX='1',PUPPETEER_SKIP_DOWNLOAD='true',PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD='1',
                HYPERFRAMES_CONFIG_DIR=str(ROOT/'cache/hyperframes-home'))
            node=shutil.which('node')
            if not node:raise RuntimeError('Node runtime unavailable; using CPU FFmpeg fallback')
            cmd=[node,'--import',(ROOT/'tools/local_only.mjs').as_uri(),str(ROOT/'node_modules/hyperframes/bin/hyperframes.mjs'),'render','--output',str(directory/'render.mp4'),
                 '--fps',str(options['fps']),'--quality','draft' if job['kind']=='preview' else 'looks','--workers','1','--no-browser-gpu']
            proc=subprocess.Popen(cmd,cwd=directory,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            lines=queue.Queue()
            def read():
                for line in proc.stdout:lines.put(line)
                lines.put(None)
            reader=threading.Thread(target=read,daemon=True);reader.start()
            deadline=time.monotonic()+max(180,duration*20)
            try:
                with (ROOT/'logs'/('hyperframes-'+job['id']+'.log')).open('w',encoding='utf-8') as trace:
                    while True:
                        progress(job['id'],self._current(job['id'])/100)
                        if time.monotonic()>deadline:raise RuntimeError('HyperFrames render timeout; CPU fallback available')
                        try:line=lines.get(timeout=.5)
                        except queue.Empty:
                            if proc.poll() is not None:break
                            continue
                        if line is None:break
                        trace.write(line);trace.flush()
                        if line.startswith('@hf-progress '):
                            event=json.loads(line[len('@hf-progress '):])
                            if event.get('total',0)>0 and 'done' in event:progress(job['id'],min(99,float(event['pct']))/100)
                if proc.wait(timeout=15):raise RuntimeError('HyperFrames failed; see local renderer trace')
                progress(job['id'],1)
                out=directory/'render.mp4'
                if not out.exists() or out.stat().st_size<1000:raise RuntimeError('HyperFrames did not create a valid output file')
                filename=job['id']+'.mp4';shutil.copy2(out,OUTPUTS/filename);return filename
            finally:
                if proc.poll() is None:
                    if os.name=='nt':subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True,timeout=10)
                    else:proc.kill()
                    proc.wait(timeout=10)
    @staticmethod
    def _current(job_id):return rows('SELECT progress FROM render_jobs WHERE id=?',(job_id,))[0]['progress']

def render_job(job_id):
    job=rows('SELECT * FROM render_jobs WHERE id=?',(job_id,))[0]
    project=rows('SELECT * FROM content_projects WHERE id=?',(job['project_id'],))[0]
    document=json.loads(rows('SELECT document FROM scripts WHERE project_id=?',(project['id'],))[0]['document'])
    stage='rendering_preview' if job['kind']=='preview' else 'rendering_final_video'
    with connect() as db:
        row=db.execute('SELECT state,pause_requested FROM render_jobs WHERE id=?',(job_id,)).fetchone()
        if row['state']=='cancelled': return
        if row['pause_requested']:
            db.execute("UPDATE render_jobs SET state='paused' WHERE id=?",(job_id,)); return
        db.execute("UPDATE render_jobs SET stage=?,updated_at=? WHERE id=?",(stage,now(),job_id))
    log(job_id,'Rendering trusted original cards on CPU. Voice/music are not synthesized in phase 1.')
    try:
        primary=HyperFramesRenderer()
        use_hyperframes=os.environ.get('CREATORFORGE_RENDERER','auto')!='ffmpeg' and primary.available()
        if use_hyperframes:
            with connect() as db:db.execute("UPDATE render_jobs SET engine='hyperframes' WHERE id=?",(job_id,))
            log(job_id,'Primary HyperFrames renderer selected; remote Node transfers blocked and Chrome sandbox required.')
            try:filename=primary.render(job,project,document)
            except RenderCancelled:raise
            except Exception as error:
                log(job_id,'HyperFrames unavailable: '+str(error)[:300]+'. Switching to CPU FFmpeg fallback.')
                with connect() as db:db.execute("UPDATE render_jobs SET engine='ffmpeg',progress=0 WHERE id=?",(job_id,))
                filename=FFmpegRenderer().render(job,project,document)
        else:
            filename=FFmpegRenderer().render(job,project,document)
        with connect() as db:
            state=db.execute('SELECT state FROM render_jobs WHERE id=?',(job_id,)).fetchone()['state']
            if state=='cancelled':
                (OUTPUTS/filename).unlink(missing_ok=True); return
            stage='awaiting_review' if job['kind']=='preview' else 'ready_to_export'
            db.execute("UPDATE render_jobs SET stage=?,state='completed',progress=100,output_path=?,updated_at=? WHERE id=?",(stage,filename,now(),job_id))
            db.execute('UPDATE content_projects SET status=?,updated_at=? WHERE id=?',(stage,now(),project['id']))
        log(job_id,'Render completed and copied from fast local temp storage. Review is required before final rendering.')
    except RenderCancelled: log(job_id,'Render cancelled; temporary files cleaned.')
    except Exception as e:
        with connect() as db: db.execute("UPDATE render_jobs SET state='failed',stage='failed',error=?,updated_at=? WHERE id=? AND state!='cancelled'",(str(e)[:2000],now(),job_id))
        log(job_id,'Render failed. See job error; retry is available.')
