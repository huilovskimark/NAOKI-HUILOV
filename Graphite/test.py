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
    shutil.rmtree(root/'releases/4')
    mod=runpy.run_path(str(root/'start.py'))
    package=root/'channel/4.zip'
    with zipfile.ZipFile(package,'w') as z:
        for f in ('app.py','index.html'):z.write(base/'releases/4'/f,f)
    for sha,expect in [('bad',1),(hashlib.sha256(package.read_bytes()).hexdigest(),4)]:
        (root/'channel/latest.json').write_text(json.dumps(dict(build=4,sha256=sha)))
        assert mod['upgrade']()==expect
    sys.path.insert(0,str(root/'releases/4'))
    import app
    assert app.required({'profile':{'upscaler':'dlss','reflex':'on'},'sdl':True})==['D3D12','DLSS','Streamline','SDL3']
    assert app.required({'profile':{'upscaler':'fsr'}})==['D3D12','FSR']
    app.platform.system=lambda:'Windows'
    app.inventory=lambda:dict(system='Windows',name='NVIDIA RTX 3070',gpu=8,ram=16,cpu=12,width=1920,height=1080)
    def fake_install():
        dest=root/'engines/tequila-0.7.1'
        dest.mkdir(parents=True)
        (dest/'tequila-launcher.exe').touch()
        return str(dest)
    app.install=fake_install
    server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    app.host='127.0.0.1:'+str(server.server_port)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1140,'height':760})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://'+app.host+'/#'+app.token)
        page.wait_for_selector('#build:text("Graphite / 4")',timeout=4000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(base/'preview.png'))
        page.click('#play')
        page.wait_for_selector('#play:text("Открыть")',timeout=3000)
        page.reload()
        page.wait_for_selector('#play:text("Открыть")',timeout=3000)
        page.select_option('#engine','v')
        page.get_by_role('button',name='Настройки',exact=True).first.click(timeout=3000)
        page.click('button:text("Настроить под мой ПК")')
        page.wait_for_selector('#notice:text("Подготовлен")',timeout=3000)
        assert page.evaluate("Object.keys(schema).length")==258
        profile=page.evaluate('form()')
        profile.update(data=d)
        app.apply_profile(profile,{},root)
        ini=root/'7952987A/settings.ini'
        assert 'rt_dynamic_shadows = off' in ini.read_text()
        assert 'texture_streaming_quality = medium' in ini.read_text()
        page.click('#undo')
        assert page.evaluate('Object.keys(activeProfile.profile).length')==0
        page.locator('section:visible .sub').get_by_text('Дополнительно').click(timeout=3000)
        page.click('summary')
        assert page.is_disabled('#scope')
        (root/'huilov-scope.exe').touch()
        page.fill('#folder',d)
        page.evaluate('refresh()')
        assert page.is_enabled('#scope')
        page.fill('#scope','65')
        assert page.evaluate('form().scope')==65
        page.evaluate("$('engine').value='r';engine()")
        page.locator('section:visible .sub').get_by_text('Плавность').click(timeout=3000)
        page.set_input_files('#csv',{'name':'test.csv','mimeType':'text/csv','buffer':b'frame_ms,pipe_wait_ms,vram_used_mb,vram_budget_mb,vram_age_ms,tex_streamed_out\n15,0,100,200,1,0\n64,22,198,200,10,4'})
        page.wait_for_selector('#results:text("22.00")',timeout=2000)
        assert 'выгрузки' in page.inner_text('#results')
        assert 'Нет данных' in page.evaluate("analyze('foo')")
        assert not errors,errors
        browser.close()
    server.shutdown()
    print('OK')
