"""Build on a developer machine with Zig 0.13.0 and Python 3.12."""
from pathlib import Path
import hashlib,zipfile,json,subprocess,os,urllib.request,sys
root=Path(__file__).resolve().parent
os.chdir(root)
runtime=root/'runtime.zip'
if '--online' not in sys.argv and not runtime.exists():
    urllib.request.urlretrieve('https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip',runtime)
if '--online' not in sys.argv and hashlib.sha256(runtime.read_bytes()).hexdigest()!='52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964':
    raise ValueError('Runtime SHA256 mismatch')
def bundle(dest,files):
    with zipfile.ZipFile(root/dest,'w',compression=zipfile.ZIP_DEFLATED) as out:
        for name,src in files.items():
            info=zipfile.ZipInfo(name)
            out.writestr(info,(root/src).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
files={name:'releases/4/'+name for name in ('app.py','index.html')}
(root/'channel').mkdir(exist_ok=True)
package=root/'channel/4.zip'
bundle(package,files)
(root/'channel/latest.json').write_text(json.dumps(dict(build=4,sha256=hashlib.sha256(package.read_bytes()).hexdigest())))
bundle('client.zip',{p:p for p in ['bootstrap.py','start.py','README.md',*files.values()]})
online='--online' in sys.argv
(root/'mode.zig').write_text('pub const online = '+('true' if online else 'false')+';')
if '--package-only' not in sys.argv:
    subprocess.run([os.getenv('ZIG','zig'),'build-exe','launcher.zig','-O','ReleaseSmall','-target','x86_64-windows-gnu','-luser32','-lurlmon','--subsystem','windows','-femit-bin='+('Graphite.exe' if online else 'Graphite-Offline.exe')],check=True)
    print(hashlib.sha256((root/('Graphite.exe' if online else 'Graphite-Offline.exe')).read_bytes()).hexdigest())
