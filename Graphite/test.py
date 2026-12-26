import os
from pathlib import Path
import runpy,tempfile,shutil,sys,json,zipfile,hashlib,threading
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    shutil.copytree(base/'releases',root/'releases')
    shutil.copyfile(base/'start.py',root/'start.py')
    (root/'local').touch()
    (root/'channel').mkdir()
    mod=runpy.run_path(str(root/'start.py'))
    package=root/'channel/2.zip'
    with zipfile.ZipFile(package,'w') as z:
        for f in ('app.py','index.html'):z.write(root/'releases/1'/f,f)
    for sha,expect in [('bad',1),(hashlib.sha256(package.read_bytes()).hexdigest(),2)]:
        (root/'channel/latest.json').write_text(json.dumps(dict(build=2,sha256=sha)))
        assert mod['upgrade']()==expect
    sys.path.insert(0,str(root/'releases/1'))
    import app
    server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    app.host='127.0.0.1:'+str(server.server_port)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1140,'height':760})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://'+app.host+'/#'+app.token)
        page.wait_for_selector('#build:text("Graphite / 1")',timeout=4000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(base/'preview.png'))
        page.click('#play')
        assert page.is_visible('#folder')
        page.select_option('#engine','r')
        page.get_by_role('button',name='Плавность').click()
        page.set_input_files('#csv',{'name':'test.csv','mimeType':'text/csv','buffer':b'frame_ms,pipe_wait_ms,vram_used_mb,vram_budget_mb,vram_age_ms,tex_streamed_out\n15,0,100,200,1,0\n64,22,198,200,10,4'})
        page.wait_for_selector('#results:text("22.00")',timeout=2000)
        assert 'выгрузки' in page.inner_text('#results')
        assert 'Нет данных' in page.evaluate("analyze('foo')")
        assert not errors,errors
        browser.close()
    server.shutdown()
    print('OK')
