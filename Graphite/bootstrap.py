import os,sys,zipfile,subprocess
from pathlib import Path
home=Path(os.environ['LOCALAPPDATA'])/'HuilovGraphite'
home.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(sys.argv[0]) as z:
    for name in ('start.py','releases/2/app.py','releases/2/index.html','README.md'):
        file=home/name
        file.parent.mkdir(parents=True,exist_ok=True)
        if not file.exists() or file.read_bytes()!=z.read(name):
            file.write_bytes(z.read(name))
sys.exit(subprocess.call([sys.executable,'-I',str(home/'start.py')],cwd=home))
