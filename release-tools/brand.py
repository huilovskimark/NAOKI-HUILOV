from pathlib import Path
import zipfile,os,re
original=Path('HUILOV-source.zip')
home='https://github.com/huilovskimark/NAOKI-HUILOV'
tg='https://t.me/+MlQ0JNCkeTBmNDQy'
prefix='vodka/launcher/'
patch={}
with zipfile.ZipFile(original) as z:
 def get(path):
  return z.read(prefix+path).decode()
 def put(path,s):
  patch[prefix+path]=s.encode()
 main='src-tauri/src/main.rs'
 s=get(main)
 for a,b in [('https://git.gtahub.st/skuza/vodka/releases',home+'/releases/latest'),('https://vodka.build/',home),('https://fluxer.gg/KWtkSeP9',tg),('https://ko-fi.com/skuza',home+'/issues')]:
  assert a in s
  s=s.replace(a,b)
 assert 'skuza' not in s.split('const COMMUNITY_LINKS:')[1].split('];')[0]
 put(main,s)
 p='src-tauri/src/platform/mod.rs'
 put(p,get(p).replace('const UPDATES: bool = cfg!(windows);','const UPDATES: bool = false;').replace('Use the manual Linux release archive','Обновите HUILOV в разделе «Сборки» Graphite').replace('vodka-win64.zip','HUILOV-Win64.zip'))
 p='src-tauri/src/diagnostics.rs'
 s=get(p)
 s=s[:s.index('pub(crate) const ISSUE_URL:')]+f'pub(crate) const ISSUE_URL: &str = "{home}/issues/new?title=HUILOV%20crash";\n\n'+s[s.index('const MAX_LINES:'):]
 put(p,s)
 p='src-tauri/src/diagnostics/tests.rs'
 s=get(p).replace('/skuza-oss/vodka/issues/new','/huilovskimark/NAOKI-HUILOV/issues/new').replace('assert_eq!(fields.len(), 4);','assert_eq!(fields.len(), 1);')
 put(p,'\n'.join(l for l in s.split('\n') if not any(('fields["'+k+'"]') in l for k in ('template','what','logs'))))
 p='src/shell.ts'
 s=get(p).replace("tx('Open the official VODKA website (vodka.build)')","'HUILOV · GitHub'")
 start=s.index('<div class="rail-links">')
 end=s.index('</div>',start)
 s=s[:start]+'''<div class="rail-links">
          <button type="button" class="rail-link website" data-action="open-link" data-link="website" aria-label="GitHub" title="${websiteTitle}"><span class="rail-link-icon">${icons.website}</span><span class="rail-link-text"><strong>GitHub</strong><small>HUILOV</small></span></button>
          <button type="button" class="rail-link fluxer" data-action="open-link" data-link="fluxer" aria-label="Telegram" title="Telegram · HUILOV"><span class="rail-link-icon"><svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20"><path d="M2 10.5 21 3 18 21 11 16 7 20 8 14 17 7 6 13Z"/></svg></span><span class="rail-link-text"><strong>Telegram</strong><small>HUILOV</small></span></button>
          <button type="button" class="rail-link kofi" data-action="open-link" data-link="kofi" aria-label="GitHub Issues" title="GitHub Issues · HUILOV"><span class="rail-link-icon">?</span><span class="rail-link-text"><strong>Issues</strong><small>GitHub</small></span></button>
        '''+s[end:]
 assert not any(x in s for x in ['vodka.build','Ko-fi','Fluxer'])
 put(p,s)
 p='src/theme.css'
 put(p,get(p)+"""
/* HUILOV desktop */
.rail-links .rail-link:is(.website,.fluxer,.kofi){background:linear-gradient(#272a30,#1c1e23)!important;color:#e8e9ed!important;border:1px solid #ffffff14!important;border-radius:9px!important;transform:none!important}
.rail-links .rail-link:hover{filter:brightness(1.25)}
.rail-link-icon{font-weight:800}
.brand b{font-style:italic;letter-spacing:-.045em}
""")
 patch[prefix+'src-tauri/icons/icon.ico']=Path('Graphite.ico').read_bytes()
 patch['vodka/HUILOV.md']=z.read('vodka/HUILOV.md')+b'\nHUILOV desktop. Based on VODKA 0.9.2, GPL-3.0-or-later. HUILOV icon, project and support links. Use Graphite to update.\n'
 with zipfile.ZipFile('branded.zip','w') as out:
  assert set(patch)<=set(z.namelist())
  for item in z.infolist():
   out.writestr(item,patch[item.filename] if item.filename in patch else z.read(item))
os.replace('branded.zip',original)
