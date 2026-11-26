"""Small subprocess bridge for the budgeted npm resolver; never runs package scripts."""
import base64, hashlib, json, sys, tarfile, time, urllib.error
from pathlib import Path
from budget import ROOT, fetch

if __name__=='__main__':
    mode,url=sys.argv[1:3]
    if mode=='metadata':
        for attempt in range(3):
            try:
                body=fetch(url,purpose='npm resolution metadata',max_bytes=20_000_000);break
            except urllib.error.URLError:
                if attempt==2:raise
                time.sleep(2**attempt)
        path=ROOT/'cache/downloads'/hashlib.sha256(url.encode()).hexdigest()
        print(str(path))
    elif mode=='package':
        dest=Path(sys.argv[3]).resolve()
        if not dest.is_relative_to(ROOT/'node_modules'): raise ValueError('Install destination outside node_modules')
        integrity=sys.argv[4]
        body=fetch(url,purpose='npm package (scripts disabled)',max_bytes=40_000_000)
        if integrity:
            algo,expected=integrity.split('-',1)
            if algo not in ['sha512','sha256','sha1']: raise ValueError('Unknown integrity algorithm')
            if base64.b64encode(hashlib.new(algo,body).digest()).decode()!=expected: raise ValueError('Package integrity mismatch')
        archive=ROOT/'cache/downloads'/hashlib.sha256(url.encode()).hexdigest()
        dest.mkdir(parents=True,exist_ok=True)
        with tarfile.open(archive) as t:
            for member in t:
                if member.name.endswith('.map'): continue  # production does not need source maps
                parts=Path(member.name).parts
                if len(parts)<2: continue
                member.name=str(Path(*parts[1:]))
                t.extract(member,dest,filter='data')
        print('installed')
