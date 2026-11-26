"""Persistent, fail-closed setup transfer ledger. Decimal MB/GB; stdlib only."""
import contextlib, hashlib, json, os, threading, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'DOWNLOAD_BUDGET.json'
_lock = threading.RLock()

@contextlib.contextmanager
def locked():
    with _lock:
        with (ROOT / 'cache' / 'budget.lock').open('a+b') as f:
            f.seek(0); f.write(b'0'); f.flush(); f.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX)
            try: yield
            finally:
                f.seek(0)
                if os.name == 'nt': msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                else: fcntl.flock(f, fcntl.LOCK_UN)

def initial():
    return dict(total_limit_bytes=1_000_000_000, phase=1,
                cumulative_phase_limits_bytes={'1':600_000_000,'2':900_000_000,'3':1_000_000_000},
                transferred_bytes=0, reserved_bytes=0, entries=[],
                accounting='HTTP response bodies; excludes TLS/header overhead and cloud documentation lookups. No model/browser auto-downloads.',
                runtime_estimates={'manual_generation': 'Local export/import: 0 bytes; Codex conversation traffic external to setup ledger',
                                   'trend_research':'Disabled in phase 1', 'youtube_upload':'Disabled in phase 1'})

def save(data):
    temp = LEDGER.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2), encoding='utf-8'); os.replace(temp, LEDGER)

def status():
    with locked():
        if not LEDGER.exists(): save(initial())
        data = json.loads(LEDGER.read_text(encoding='utf-8'))
    data['remaining_bytes'] = data['total_limit_bytes'] - data['transferred_bytes'] - data['reserved_bytes']
    return data

def fetch(url, target=None, purpose='setup', max_bytes=30_000_000):
    """Check local cache, inspect response size, reserve BEFORE reading; reject unknown."""
    cache = ROOT / 'cache' / 'downloads' / hashlib.sha256(url.encode()).hexdigest()
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        body = cache.read_bytes()
        if target: Path(target).write_bytes(body)
        return body
    req = urllib.request.Request(url, headers={'User-Agent':'CreatorForge-Setup/0.1','Accept-Encoding':'identity',
                                              'Accept':'application/vnd.npm.install-v1+json, application/json, */*'})
    with urllib.request.urlopen(req, timeout=45) as response:
        size = response.headers.get('Content-Length')
        if not size or not size.isdigit(): raise RuntimeError('Unknown transfer size; download stopped: '+url)
        size = int(size)
        if size > max_bytes: raise RuntimeError('Transfer exceeds resource estimate: '+url)
        entry = dict(url=url, purpose=purpose, estimated_bytes=size, actual_bytes=0, state='proposed', timestamp=time.time())
        with locked():
            data = json.loads(LEDGER.read_text()) if LEDGER.exists() else initial()
            ceiling = min(data['total_limit_bytes'], data['cumulative_phase_limits_bytes'][str(data['phase'])])
            if data['transferred_bytes']+data['reserved_bytes']+size > ceiling:
                entry['state']='blocked_budget'; data['entries'].append(entry); save(data)
                raise RuntimeError('Insufficient phase budget')
            data['reserved_bytes'] += size; data['entries'].append(entry); index=len(data['entries'])-1; save(data)
        body=bytearray()
        try:
            while len(body) < size:
                chunk=response.read(min(65536,size-len(body)))
                if not chunk: break
                body.extend(chunk)
            if len(body)!=size: raise RuntimeError('Incomplete transfer')
            cache.write_bytes(body)
            if target: Path(target).write_bytes(body)
            return bytes(body)
        finally:
            with locked():
                data=json.loads(LEDGER.read_text()); data['reserved_bytes']-=size
                data['transferred_bytes']+=len(body); data['entries'][index].update(actual_bytes=len(body),state='complete' if len(body)==size else 'interrupted')
                save(data)

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('url',nargs='?'); p.add_argument('--output'); args=p.parse_args()
    if args.url: fetch(args.url,args.output)
    else: print(json.dumps(status(),indent=2))
