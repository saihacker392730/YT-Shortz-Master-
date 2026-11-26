"""Restore the recorded lock graph with no semver updates, scripts or untracked transfers."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    graph=json.loads((ROOT/'DEPENDENCIES.lock.json').read_text())
    for package in graph['packages']:
        target=ROOT/package['path']
        if (target/'package.json').exists():continue
        subprocess.run([sys.executable,str(ROOT/'tools/fetch_resource.py'),'package',package['url'],str(target),package.get('integrity','')],check=True,cwd=ROOT)
    print('Recorded package graph restored. No install hooks executed.')
