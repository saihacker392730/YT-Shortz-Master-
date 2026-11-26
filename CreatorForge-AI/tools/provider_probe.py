"""Check the official control interface without signing in or sending an AI request."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'runtime/python-libs'),str(ROOT)]
from backend.providers import codex
try:
    result=codex.status();result['control_surface_responded']=True
except Exception as error:
    result={'control_surface_responded':False,'authenticated':False,'generation_connected':False,'manual_available':True,'mode':'manual_desktop','error':str(error)}
finally:codex.close()
(ROOT/'docs/provider-test.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
