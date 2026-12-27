import os,sys,subprocess,traceback
from pathlib import Path
base=Path(__file__).resolve().parent
home=base.parent
with (home/'graphite.log').open('w',encoding='utf8') as log:
    try:
        for name in ('start.py','releases/5/app.py','releases/5/index.html','README.md'):
            file=home/name
            file.parent.mkdir(parents=True,exist_ok=True)
            data=(base/name).read_bytes()
            if not file.exists() or file.read_bytes()!=data:
                tmp=file.with_suffix('.tmp-'+str(os.getpid()))
                tmp.write_bytes(data)
                tmp.replace(file)
        sys.exit(subprocess.call([sys.executable,'-I',str(home/'start.py')],cwd=home,stdout=log,stderr=log))
    except Exception:
        traceback.print_exc(file=log)
        sys.exit(1)
