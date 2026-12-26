import os,sys,json,secrets,subprocess,hashlib,webbrowser,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
here=Path(__file__).resolve().parent
root=here.parents[1]
cfg=root/'settings.json'
parts={'D3D12':'D3D12/D3D12Core.dll','DLSS':'dlss/nvngx_dlss.dll','Streamline':'streamline/sl.interposer.dll','FSR':'fsr/amd_fidelityfx_upscaler_dx12.dll','SDL3':'SDL3.dll'}
def check(p,sha):
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('Нет проверенного файла '+p.name+' · выберите исходную папку релиза')
def plan(s,action):
    r=Path(s['folder'])
    game=Path(s['game'])
    if not r.is_absolute() or not r.is_dir():raise ValueError('Выберите папку сборки')
    env=os.environ.copy()
    ps=[str(Path(os.getenv('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-File']
    if action in parts:
        if s['engine']!='v':raise ValueError('Только для VODKA')
        script=r/'scripts/get-runtimes.ps1'
        check(script,'ba11ad8e0df025809f53a8430f3a46ba0d16d83bb72892432857b888b22389d2')
        return ps+[str(script),'-Destination',str(r),'-Components',action],r,env
    if action!='play' or not game.is_absolute() or not game.is_file() or game.suffix.lower()!='.exe':raise ValueError('Выберите EXE игры')
    if s['engine']=='r':
        check(r/'source/target/release/darner.exe','a7d192d8c6e93305d1ec2fcb7ac2578007052fc7da34d6c3c1d4e6e8a8d835cf')
        script=r/'Launch-Huilov745.ps1'
        check(script,'50779c5f787e4f7b74cb7ab551e4cb8365fff608f0b3d941d5e661c3d4b41cf4')
        return ps+[str(script),'-GameDir',str(game.parent)]+(['-Diagnostic30'] if s['fps']=='30' else []),r,env
    if not (r/'vodka.exe').is_file():raise ValueError('Не найден vodka.exe')
    if not (r/parts['D3D12']).is_file():raise ValueError('Установите D3D12 в разделе «Модули»')
    if s['fps'] in ('30','60'):env['LARP_FRAME_RATE']=s['fps']
    for k,d in [('DLSS_PATH','dlss'),('STREAMLINE_DIR','streamline'),('FSR_PATH','fsr')]:
        if (r/d).is_dir():env['LARP_'+k]=str(r/d)
    return [str(r/'vodka.exe'),'run',str(game),'--execute','--console','series-s'],r,env
lock=threading.Lock()
child=None
def api(a,s):
    global child
    if a=='load':return json.loads(cfg.read_text('utf8')) if cfg.exists() else {}
    if a=='status':
        p=Path(s['folder'])
        return dict(update=os.getenv("GRAPHITE_STATUS","Проверка не проводилась"),build=here.name,auto=not (root/'manual').exists(),installed=[k for k,v in parts.items() if p.is_absolute() and (p/v).is_file()],busy=child is not None and child.poll() is None)
    if a=='save':
        tmp=cfg.with_suffix('.tmp')
        tmp.write_text(json.dumps(s),'utf8')
        tmp.replace(cfg)
        return 'Сохранено'
    if a=='auto':
        f=root/'manual'
        if f.exists():f.unlink()
        else:f.touch()
        return 'Настройки обновлены'
    if a in ('folder','game'):
        import tkinter as tk
        from tkinter import filedialog
        w=tk.Tk();w.withdraw();w.attributes('-topmost',True)
        try:return filedialog.askdirectory(parent=w) if a=='folder' else filedialog.askopenfilename(parent=w,filetypes=[('EXE','*.exe')])
        finally:w.destroy()
    if child and child.poll() is None:raise ValueError('Дождитесь завершения процесса')
    cmd,cwd,env=plan(s,a)
    if os.name!='nt':raise ValueError('Запуск доступен на Windows')
    if a=='play':
        child=subprocess.Popen(cmd,cwd=cwd,env=env)
        time.sleep(1)
        if child.poll() not in (None,0):raise ValueError('Ошибка запуска · проверьте консоль')
        return 'Команда запуска отправлена'
    subprocess.run(cmd,cwd=cwd,env=env,check=True)
    if not (cwd/parts[a]).is_file():raise ValueError('Установка не подтверждена')
    return 'Установлено · '+a
token=secrets.token_hex(24)
last=time.time()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,data,typ):
        self.send_response(200)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!=host:return self.send_error(404)
        self.reply((here/'index.html').read_bytes(),'text/html')
    def do_POST(self):
        global last
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Session')!=token:return self.send_error(403)
        last=time.time()
        try:
            a,s=json.loads(self.rfile.read(min(32000,int(self.headers['Content-Length']))))
            with lock:result={'ok':api(a,s)}
        except Exception as e:result={'error':str(e)}
        self.reply(json.dumps(result).encode(),'application/json')
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    url='http://'+host+'/#'+token
    edge=Path(os.getenv('ProgramFiles(x86)','/nonexistent'))/'Microsoft/Edge/Application/msedge.exe'
    if edge.is_file():subprocess.Popen([str(edge),'--app='+url,'--window-size=1140,760'])
    else:webbrowser.open(url)
    server.timeout=2
    while time.time()-last<180 or lock.locked() or (child and child.poll() is None):server.handle_request()
