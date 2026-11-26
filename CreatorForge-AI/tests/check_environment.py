import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
import fastapi,uvicorn
from backend.db import initialize,rows
initialize()
print('FastAPI',fastapi.__version__,'Uvicorn',uvicorn.__version__)
print('Database tables:',len(rows("SELECT name FROM sqlite_master WHERE type='table'")))
