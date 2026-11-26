"""Record real local acceptance commands. Never install dependencies implicitly."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
COMMANDS=[
 ('typescript',['node','node_modules/typescript/bin/tsc','--noEmit','-p','frontend/tsconfig.json']),
 ('frontend_build',['node','node_modules/vite/bin/vite.js','build','--config','frontend/vite.config.ts']),
 ('integration_tests',[sys.executable,'-u','tests/test_phase1.py']),
 ('windows_launchers',[sys.executable,'-u','tests/test_launchers.py']),
]
if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    report={'date':'2026-11-25','checks':[]}
    for name,command in COMMANDS:
        print('Running',name,flush=True);started=time.monotonic()
        try:
            result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
            output=result.stdout+result.stderr;code=result.returncode
        except subprocess.TimeoutExpired as e:output='Command exceeded 180 seconds';code=-1
        (ROOT/'docs'/f'verify-{name}.txt').write_text(output,encoding='utf-8')
        check={'name':name,'passed':code==0,'exit_code':code,'seconds':round(time.monotonic()-started,3),'log':f'docs/verify-{name}.txt'}
        report['checks'].append(check);(ROOT/'docs/PHASE1_TEST_REPORT.json').write_text(json.dumps(report,indent=2))
        print(name,code,output[-3500:],flush=True)
        if code:sys.exit(code)
    print('All local acceptance commands passed.',flush=True)
