from pathlib import Path
import json,hashlib,zipfile,sys,subprocess,os,tempfile,shutil
root=Path(__file__).resolve().parent
from urllib.request import urlopen
url='https://raw.githubusercontent.com/huilovskimark/NAOKI-HUILOV/graphite-4/Graphite/channel/'
def get(name):
    with urlopen(url+name, timeout=4) as response:
        if response.geturl()!=url+name:raise ValueError("redirect")
        return response.read(8000001)
def upgrade():
    active=root/'active'
    old=int(active.read_text()) if active.exists() else (5 if (root/'releases/5/app.py').exists() else 1)
    if old<5 and (root/'releases/5/app.py').exists() and not (root/'manual').exists():
        (root/'previous').write_text(str(old))
        active.write_text('5')
        old=5
    ch=root/'channel'
    try:
        if (root/'manual').exists():
            os.environ['GRAPHITE_STATUS']='Обновления отключены'
            return old
        os.environ['GRAPHITE_STATUS']='Канал недоступен или пакет отклонён. Сохранена текущая версия.'
        ch.mkdir(exist_ok=True)
        local=(ch/'latest.json').exists() and (root/'local').exists()
        if not local:
            m=json.loads(get('latest.json'))
            v=int(m['build'])
            if v>old:
                data=get(str(v)+'.zip')
                if hashlib.sha256(data).hexdigest()!=m['sha256']:raise ValueError('SHA256')
                (ch/f'{v}.zip').write_bytes(data)
            (ch/'latest.json').write_text(json.dumps(m))
        m=json.loads((ch/'latest.json').read_text())
        v=int(m['build'])
        if v<=old:
            os.environ['GRAPHITE_STATUS']=('Локальный канал' if local else 'GitHub')+' · обновлений нет'
            return old
        z=ch/f'{v}.zip'
        if z.stat().st_size>8000000 or hashlib.sha256(z.read_bytes()).hexdigest()!=m['sha256']:raise ValueError('SHA256')
        dest=root/'releases'/str(v)
        stage=Path(tempfile.mkdtemp(dir=root/'releases'))
        try:
            with zipfile.ZipFile(z) as f:
                for name in ('app.py','index.html'):
                    if f.getinfo(name).file_size>4000000:raise ValueError('size')
                    data=f.read(name)
                    if name=='app.py':compile(data,name,'exec')
                    elif b'</html>' not in data:raise ValueError('HTML')
                    (stage/name).write_bytes(data)
            stage.rename(dest)
            (root/'previous').write_text(str(old))
            (root/'next').write_text(str(v))
            os.replace(root/'next',active)
        finally:shutil.rmtree(stage,ignore_errors=True)
        os.environ['GRAPHITE_STATUS']='Установлена сборка '+str(v)
        return v
    except Exception as e:
        print('Update rejected:',e)
        return old
if __name__=='__main__':
    v=upgrade()
    rc=subprocess.call([sys.executable,"-I",str(root/'releases'/str(v)/'app.py')])
    if rc and (root/'previous').exists():
        (root/'manual').touch()
        shutil.copyfile(root/'previous',root/'active')
        print('Previous build restored. Restart Graphite.')
    sys.exit(rc)
