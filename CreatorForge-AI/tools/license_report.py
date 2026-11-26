import json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    lock=json.loads((ROOT/'DEPENDENCIES.lock.json').read_text())
    for item in lock['packages']:
        package=ROOT/item['path'];meta=json.loads((package/'package.json').read_text(encoding='utf-8'))
        item['license']=meta.get('license','UNSPECIFIED — review notices')
        item['notices']=[str(p.relative_to(ROOT)).replace('\\','/') for p in package.iterdir() if p.is_file() and any(w in p.name.lower() for w in ['license','notice','copying'])]
        for notice in item['notices']:
            source=ROOT/notice
            if source.stat().st_size<150_000:
                target=ROOT/'docs/third-party-licenses'/((item['name']+'-'+item['version']).replace('/','_'))/source.name
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    (ROOT/'DEPENDENCIES.lock.json').write_text(json.dumps(lock,indent=2))
    (ROOT/'docs/NODE_LICENSE_INVENTORY.json').write_text(json.dumps(lock['packages'],indent=2))
    print('License metadata recorded for',len(lock['packages']),'packages')
    sys.path.insert(0,str(ROOT/'runtime/python-libs'))
    import importlib.metadata
    for name in ['fastapi','starlette','uvicorn','pydantic','pydantic_core','anyio','h11','click','typing_extensions']:
        distribution=importlib.metadata.distribution(name)
        for file in distribution.files or []:
            if any(w in file.name.lower() for w in ['license','notice','copying']):
                source=Path(distribution.locate_file(file))
                if source.is_file() and source.stat().st_size<150_000:
                    target=ROOT/'docs/third-party-licenses'/name/file.name
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
