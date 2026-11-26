"""Trusted original 3-second animation; never install browser or call a cloud API."""
import json, os, shutil, subprocess, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run():
    report={'version':'0.9.94','passed':False,'production_adapter':'gated','browser_downloaded':False,'model_downloaded':False,'telemetry':'disabled'}
    target=ROOT/'docs/hyperframes-smoke.json'
    composition=ROOT/'templates/hyperframes-smoke';assets=composition/'assets';assets.mkdir(exist_ok=True)
    browsers=[Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe',Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe']
    browser=next((p for p in browsers if p.exists()),None)
    cli=ROOT/'node_modules/hyperframes/bin/hyperframes.mjs'
    try:
        if not browser: raise RuntimeError('No installed Chrome/Edge; automatic browser downloads blocked by budget policy')
        if not cli.exists(): raise RuntimeError('Pinned HyperFrames package not installed')
        shutil.copy2(ROOT/'assets/fonts/Inter-Variable.ttf',assets/'Inter.ttf')
        shutil.copy2(ROOT/'node_modules/gsap/dist/gsap.min.js',assets/'gsap.min.js')
        env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ['TOKEN','SECRET','API_KEY','AUTH_','CREATORFORGE_CONTROL'])}
        env.update(HYPERFRAMES_BROWSER_PATH=str(browser),PRODUCER_HEADLESS_SHELL_PATH=str(browser),
          HYPERFRAMES_FFMPEG_PATH=str(ROOT/'tools/ffmpeg.exe'),HYPERFRAMES_FFPROBE_PATH=str(ROOT/'tools/ffprobe.exe'),
          HYPERFRAMES_NO_TELEMETRY='1',DO_NOT_TRACK='1',HYPERFRAMES_CHROME_SANDBOX='1',PUPPETEER_SKIP_DOWNLOAD='true',PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD='1',
          HYPERFRAMES_CONFIG_DIR=str(ROOT/'cache/hyperframes-home'),PATH=str(ROOT/'tools')+os.pathsep+os.environ['PATH'])
        output=ROOT/'outputs/hyperframes-smoke.mp4'
        command=[shutil.which('node'),'--import',(ROOT/'tools/local_only.mjs').as_uri(),str(cli),'render','--output',str(output),'--fps','24','--quality','draft','--workers','1','--no-browser-gpu']
        started=time.monotonic()
        with (ROOT/'logs/hyperframes-smoke.log').open('w',encoding='utf-8') as log:
            result=subprocess.run(command,cwd=composition,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=150)
        report['command']='hyperframes render --output outputs/hyperframes-smoke.mp4 --fps 24 --quality draft --workers 1 --no-browser-gpu'
        if result.returncode: raise RuntimeError((ROOT/'logs/hyperframes-smoke.log').read_text(encoding='utf-8')[-3500:])
        probe=json.loads(subprocess.check_output([str(ROOT/'tools/ffprobe.exe'),'-v','error','-show_format','-show_streams','-of','json',str(output)],text=True))
        stream=next(s for s in probe['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'])!=(720,1280) or abs(float(probe['format']['duration'])-3)>.15: raise RuntimeError('Rendered dimensions or duration do not match original composition')
        report.update(passed=True,width=720,height=1280,duration=float(probe['format']['duration']),output_bytes=output.stat().st_size,elapsed_seconds=round(time.monotonic()-started,2))
        for sec in [0.3,1.5,2.7]:
            subprocess.run([str(ROOT/'tools/ffmpeg.exe'),'-v','error','-y','-ss',str(sec),'-i',str(output),'-frames:v','1',str(ROOT/'docs'/f'hyperframes-frame-{sec}.png')],check=True)
    except Exception as e: report['blocker']=str(e)[:4000]
    target.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))

if __name__=='__main__':run()
