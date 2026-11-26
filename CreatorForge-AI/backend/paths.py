import json, os, shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get('CREATORFORGE_DATA_DIR',ROOT/'data')).resolve()
OUTPUTS=Path(os.environ.get('CREATORFORGE_OUTPUT_DIR',ROOT/'outputs')).resolve()
for p in [DATA,OUTPUTS,ROOT/'projects',ROOT/'logs',ROOT/'cache']: p.mkdir(parents=True,exist_ok=True)
DB=DATA/'creatorforge.sqlite3'

def within(base, relative):
    base=Path(base).resolve(); path=(base/relative).resolve()
    if not path.is_relative_to(base) or path==base: raise ValueError('Path escapes approved directory')
    return path

def tool(name):
    ext='.exe' if os.name=='nt' else ''
    local=ROOT/'tools'/(name+ext)
    return str(local) if local.exists() else shutil.which(name)
