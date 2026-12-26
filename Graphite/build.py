from pathlib import Path
import hashlib,zipfile,json,shutil
root=Path(__file__).resolve().parent
def bundle(dest,files):
    with zipfile.ZipFile(root/dest,'a',compression=zipfile.ZIP_DEFLATED) as out:
        for name,src in files.items():
            info=zipfile.ZipInfo(name)
            out.writestr(info,(root/src).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
files={name:'releases/1/'+name for name in ('app.py','index.html')}
(root/'channel').mkdir(exist_ok=True)
package=root/'channel/1.zip'
package.unlink(missing_ok=True)
bundle(package,files)
(root/'channel/latest.json').write_text(json.dumps(dict(build=1,sha256=hashlib.sha256(package.read_bytes()).hexdigest())))
shutil.copyfile(root/'shell.exe',root/'Graphite.exe')
bundle('Graphite.exe',{'__main__.py':'bootstrap.py','start.py':'start.py','README.md':'README.md',**{p:p for p in files.values()}})
print(hashlib.sha256((root/'Graphite.exe').read_bytes()).hexdigest())
