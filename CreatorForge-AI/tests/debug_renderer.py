import sys,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
from backend.renderers import write_ass
tmp=ROOT/'cache/renderer-debug';tmp.mkdir(exist_ok=True)
print('Copy fonts',flush=True);shutil.copytree(ROOT/'assets/fonts',tmp/'fonts',dirs_exist_ok=True)
print('Write captions',flush=True);write_ass([{'caption':'An original idea','duration':3}],tmp/'captions.ass',720,1280)
print('Start FFmpeg with ASS',flush=True)
subprocess.run([str(ROOT/'tools/ffmpeg.exe'),'-hide_banner','-loglevel','verbose','-nostdin','-y','-f','lavfi','-i','color=c=0x161022:s=720x1280:r=24','-t','3','-vf','ass=filename=captions.ass:fontsdir=fonts','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','-progress','pipe:1',str(tmp/'debug.mp4')],cwd=tmp,timeout=45)
