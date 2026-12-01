"""Archive the source, data, verified outputs and finished files, recording SHA-256 per item."""
import argparse,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def package(destination):
    dest=Path(destination).resolve();dest.parent.mkdir(parents=True,exist_ok=True)
    chosen={}
    for name in ['src','tests','data','outputs','assets','files','docs']:
        for p in sorted((ROOT/name).rglob('*')):
            if p.is_file() and p.resolve()!=dest and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.ndjson','.zip'):
                chosen[p.relative_to(ROOT).as_posix()]=p.read_bytes()
    for name in ['README.md','reproduce.py','serve.py','package_project.py','package.json','requirements.txt','requirements-browser.txt','requirements-web.txt','Dockerfile','.dockerignore','render.yaml','prepare_repository.py']:
        chosen[name]=(ROOT/name).read_bytes()
    m=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(chosen.items()))
    chosen['MANIFEST.sha256']=m.encode()
    with zipfile.ZipFile(dest,'w') as z:
        for k,v in sorted(chosen.items()):
            i=zipfile.ZipInfo('Centerland/'+k,date_time=(2026,11,27,12,0,0));i.external_attr=0o644<<16
            z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for row in m.splitlines():
            h,n=row.split('  ',1);assert hashlib.sha256(z.read('Centerland/'+n)).hexdigest()==h
    return len(chosen)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('destination');a=ap.parse_args();print(package(a.destination),'entries verified')
