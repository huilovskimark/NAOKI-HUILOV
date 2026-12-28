#![cfg_attr(windows, windows_subsystem = "windows")]
use serde_json::{json, Value as V};
use sha2::{Digest, Sha256};
use std::io::Write;
use std::{
    fs,
    io::{self, Read},
    path::{Path, PathBuf},
    process::Command,
    sync::{Arc, Mutex},
    thread,
    time::Duration,
};
type R<T> = Result<T, Box<dyn std::error::Error>>;
const REPOS: [&str; 8] = [
    "recompdev/tequila",
    "sammwyy/xvalkyrie",
    "rpatty-dev/PercyScarlett",
    "OnlyMoisties/GTA6-BootTest",
    "TrustNo1/Darner",
    "ClemEsBot1/vodka-continued",
    "larp-more-better/larp-more-better",
    "huilovskimark/NAOKI-HUILOV",
];
const SUSPECT:usize=40;
fn repository(i:usize)->&'static str{if i==SUSPECT{"DKSus17/Suspect"}else{REPOS[i]}}
fn hub(i: usize) -> bool {
    matches!(i, 4 | 5)
}
fn host(i: usize) -> String {
    format!(
        "https://{}/{}",
        if hub(i) {
            "git.gtahub.st"
        } else {
            "github.com"
        },
        repository(i)
    )
}
fn get(i: usize, url: String, limit: u64) -> R<Vec<u8>> {
    let mut body = Vec::new();
    request(i, url)?
        .into_reader()
        .take(limit + 1)
        .read_to_end(&mut body)?;
    if body.len() as u64 > limit {
        return Err("Слишком большой ответ".into());
    }
    Ok(body)
}
fn request(i: usize, url: String) -> R<ureq::Response> {
 request_repo(i,url,repository(i))
}
fn request_repo(i:usize,mut url:String,repo:&str)->R<ureq::Response>{
    let client = ureq::AgentBuilder::new()
        .try_proxy_from_env(true)
        .tls_connector(Arc::new(native_tls::TlsConnector::new()?))
        .redirects(0)
        .timeout_connect(Duration::from_secs(12)).timeout_read(Duration::from_secs(20)).timeout(Duration::from_secs(600))
        .build();
    for _ in 0..4 {

        let allowed = if hub(i) {
            [
                format!("https://git.gtahub.st/api/v1/repos/{repo}/releases/"),
                format!("https://git.gtahub.st/{repo}/releases/download/"),
                format!("https://lucia.st/git/{repo}/"),
            ]
            .iter()
            .any(|s| url.starts_with(s))
        } else {
            [
                format!("https://api.github.com/repos/{repo}/releases/"),
                format!("https://github.com/{repo}/releases/download/"),
                "https://release-assets.githubusercontent.com/".into(),
                "https://objects.githubusercontent.com/".into(),
            ]
            .iter()
            .any(|s| url.starts_with(s))
        };
        let path = url.split('?').next().unwrap();
        if (!allowed && url!=format!("https://api.github.com/repos/{repo}/releases?per_page=40")) || path.contains("..") || path.contains(['\\', '%']) {
            return Err("Недопустимый адрес".into());
        }
        catalog::allow(&url)?;
        let r = client
            .get(&url)
            .set("User-Agent", "Graphite/0.7.1")
            .call()
            .map_err(|e| match e {
                ureq::Error::Status(n, r) => catalog::failure(&url,n,&r),
                _ => "Источник недоступен".into(),
            })?;
        if r.status() == 200 {
            return Ok(r);
        }
        url = r.header("Location").ok_or("Нет адреса")?.to_string();
    }
    Err("Слишком много перенаправлений".into())
}
fn valid(h: &str) -> bool {
    h.len() == 64 && h.bytes().all(|b| b.is_ascii_hexdigit())
}
fn release(i: usize, pin: bool) -> R<V> {
    let api = if hub(i) {
        "git.gtahub.st/api/v1"
    } else {
        "api.github.com"
    };
    let id = match (i, pin) {
        (4, true) => "4428",
        (5, true) => "21927",
        _ => "latest",
    };
    let j: V = if i==7 {
        let all=catalog::channel()?;
        let list=all.as_array().ok_or("Неизвестный ответ GitHub")?;
        list.iter().filter(|r|r["draft"]==false && r["tag_name"].as_str().is_some_and(|s|s.starts_with("huilov-core-"))).max_by_key(|r|r["published_at"].as_str().unwrap_or("").to_string())
          .or_else(||list.iter().find(|r|r["tag_name"]=="huilov-092-4")).cloned().ok_or("Нет выпуска HUILOV")?
    } else {serde_json::from_slice(&get(
        i,
        format!("https://{api}/repos/{}/releases/{id}", repository(i)),
        4000000,
    )?)?};
    parse_release(i,&j)
}
fn parse_release(i:usize,j:&V)->R<V>{
    let tag = j["tag_name"].as_str().ok_or("Нет версии")?;
    if i == 7
        && !j["assets"]
            .as_array()
            .is_some_and(|a| a.iter().any(|v| v["name"] == "HUILOV-source.zip"))
    {
        return Err("Нет комплекта исходников".into());
    }
    let mut assets = j["assets"]
        .as_array()
        .ok_or("Нет пакетов")?
        .iter()
        .filter(|a| {
            let n = a["name"].as_str().unwrap_or("");
            match i {
                0 => n == "tequila-win64.zip",
                1 => n == "XValkyrie-Win-x86_64-Portable.zip",
                2 => n.starts_with("PercyScarlett_") && n.ends_with("_runtime_Win64.zip"),
                3 => n.starts_with("GTA6-BootTest-") && n.ends_with("-win64.zip"),
                4 => n == "darner.exe",
                5 => n == "vodka-continued-win64.zip",
                7 => n == "HUILOV-Win64.zip",
                SUSPECT => n=="Suspect-Launcher.exe",
                _ => n.starts_with("LarpMoreBetter-") && n.ends_with(".zip"),
            }
        });
    let asset = assets.next().ok_or("Нет пакета Windows")?;
    if assets.next().is_some() {
        return Err("Несколько пакетов".into());
    }
    let name = asset["name"].as_str().unwrap();
    let url = format!("{}/releases/download/{tag}/{name}", host(i));
    if asset["browser_download_url"] != url {
        return Err("Неверный адрес файла".into());
    }
    let hash = match i {
        4 => j["body"]
            .as_str()
            .unwrap_or("")
            .lines()
            .find_map(|l| {
                l.trim()
                    .to_lowercase()
                    .strip_prefix("sha256 of darner.exe:")
                    .map(|h| h.trim().to_string())
            })
            .unwrap_or_default(),
        5 if tag == "vodka-continued-1.1.2" => {
            "08af47d1971f2408592dcb91b93c2eef5326f344479b908a4c0bbff213cd7cb9".into()
        }
        5 => String::from_utf8(get(
            i,
            format!("{}/releases/download/{tag}/SHA256SUMS.txt", host(i)),
            32000,
        )?)?
        .lines()
        .find_map(|l| {
            let mut p = l.split_whitespace();
            let h = p.next()?;
            (p.next() == Some(name)).then(|| h.to_owned())
        })
        .unwrap_or_default(),
        _ => asset["digest"]
            .as_str()
            .unwrap_or("")
            .trim_start_matches("sha256:")
            .to_string(),
    };
    if !valid(&hash) {
        return Err("Нет SHA-256".into());
    }
    Ok(json!({"tag":tag,"hash":hash,"url":url,"mb":asset["size"].as_u64().unwrap_or(0)/1000000}))
}
fn unpack(data: fs::File, root: &Path, job:&Job) -> R<Vec<String>> {
    let mut z = zip::ZipArchive::new(data)?;
    if z.len() > 20000 {
        return Err("Слишком много файлов".into());
    }
    let mut left = 2000000000u64;
    let mut apps = vec![];
    for i in 0..z.len() {
        if cancelled(job){return Err("Установка отменена".into())}
        let mut f = z.by_index(i)?;
        let name = f.name().replace('\\', "/");
        if f.is_symlink()
            || name.starts_with('/')
            || name.contains(':')
            || name.split('/').any(|x| {
                x.ends_with(['.', ' '])
                    || matches!(
                        x.split('.').next().unwrap().to_ascii_uppercase().as_str(),
                        "CON" | "PRN" | "AUX" | "NUL" | "COM1" | "LPT1"
                    )
            })
        {
            return Err("Небезопасный путь в архиве".into());
        }
        if f.is_dir() {
            continue;
        }
        let path = root.join(&name);
        fs::create_dir_all(path.parent().unwrap())?;
        let bytes = io::copy(
            &mut (&mut f).take(left + 1),
            &mut fs::File::create_new(path)?,
        )?;
        left = left.checked_sub(bytes).ok_or("Архив слишком большой")?;
        if name.to_ascii_lowercase().ends_with(".exe") {
            apps.push(name)
        }
    }
    Ok(apps)
}
type Job = Arc<Mutex<V>>;
fn cancelled(job: &Job) -> bool {
    job.lock().unwrap()["cancel"] == true
}
fn checked_download(mut r: impl Read, path: &Path, hash: &str, total: u64, job: &Job) -> R<()> {
    let mut file = fs::File::create_new(path)?;
    let mut digest = Sha256::new();
    let mut block = [0u8; 65536];
    let mut done = 0u64;
    loop {
        if cancelled(job) {
            return Err("Загрузка отменена".into());
        }
        let n = r.read(&mut block)?;
        if n == 0 {
            break;
        }
        done += n as u64;
        if done > 400000000 || total > 0 && done > total {
            return Err("Превышен размер пакета".into());
        }
        digest.update(&block[..n]);
        file.write_all(&block[..n])?;
        let mut j = job.lock().unwrap();
        j["done"] = json!(done);
        j["total"] = json!(total);
    }
    if total > 0 && done != total {
        return Err("Неполная загрузка".into());
    }
    if format!("{:x}", digest.finalize()) != hash {
        return Err("SHA-256 не совпадает. Установка прекращена".into());
    }
    file.sync_all()?;
    Ok(())
}
fn install(i: usize, root: &Path, a: &V, job: &Job) -> R<()> {
    let hash = a["hash"]
        .as_str()
        .filter(|v| valid(v))
        .ok_or("Нет SHA-256")?;
    fs::create_dir_all(root)?;
    let dest = root.join(hash);
    if dest.exists() {
        return Err("Версия уже есть в папке сборок".into());
    }
    let tmp = root.join(format!("stage-{}", rand::random::<u64>()));
    fs::create_dir(&tmp)?;
    let result = (|| -> R<()> {
        let archive = tmp.join("payload.part");
        let body = tmp.join("package");
        fs::create_dir(&body)?;
        let url = a["url"].as_str().ok_or("Нет адреса")?.to_owned();
        if cancelled(job){return Err("Загрузка отменена".into())}
        let response = if (8..SUSPECT).contains(&i){request_repo(i,url,&custom::validate(a)?)?}else{request(i, url)?};
        job.lock().unwrap()["phase"]=json!("Загрузка");
        let len = response
            .header("Content-Length")
            .and_then(|h| h.parse().ok())
            .unwrap_or(0);
        checked_download(response.into_reader(), &archive, hash, len, job)?;
        job.lock().unwrap()["phase"] = json!("Распаковка");
        let mut apps = if i==SUSPECT{
            fs::rename(&archive,body.join("Suspect-Launcher.exe"))?;
            vec!["Suspect-Launcher.exe".into()]
        }else if i == 4 {
            fs::rename(&archive, body.join("darner.exe"))?;
            vec!["darner.exe".into()]
        } else {
            unpack(fs::File::open(&archive)?, &body,job)?
        };
        if cancelled(job) {
            return Err("Установка отменена".into());
        }
        if (8..SUSPECT).contains(&i)&&apps.is_empty(){return Err("В архиве нет приложения Windows".into())}
        let choices=apps.clone();
        if apps.len() > 1 {
            apps.retain(|s| {
                let s = s.to_ascii_lowercase();
                s.ends_with("launcher.exe") || s.ends_with("larpmorebetter.exe")
            })
        }
        if i==7 {
            let modern=a["tag"].as_str().is_some_and(|t|t.starts_with("huilov-core-"));
            let (core,launcher)=if modern{("huilov-core.exe","HUILOV-Launcher.exe")}else{("vodka.exe","vodka-launcher.exe")};
            if !body.join(core).is_file()||!body.join(launcher).is_file(){return Err("Не хватает ядра или лаунчера HUILOV".into())}
            apps=vec![launcher.into()];
        }
        let mut record = a.clone();
        if apps.len()!=1 { record["apps"]=json!(choices); }
        {
            let mut j=job.lock().unwrap();
            if j["cancel"]==true{return Err("Установка отменена".into())}
            j["phase"]=json!("Завершение");
        }
        if apps.len() == 1 {
            record["exe"] = json!(apps[0])
        }
        let previous = load(root.join("active.json"));
        if previous["hash"].as_str().is_some_and(valid) {
            store(root, "previous.json", &serde_json::to_vec(&previous)?)?
        }
        fs::rename(&body, &dest)?;
        if let Err(e) = store(root, "active.json", &serde_json::to_vec(&record)?) {
            let _ = fs::rename(&dest, &body);
            return Err(e);
        }
        Ok(())
    })();
    let _ = fs::remove_dir_all(tmp);
    result
}
fn rollback(root: &Path) -> R<()> {
    let previous = load(root.join("previous.json"));
    let active = load(root.join("active.json"));
    let h = previous["hash"]
        .as_str()
        .filter(|v| valid(v))
        .ok_or("Нет предыдущей версии")?;
    if !root.join(h).is_dir() {
        return Err("Предыдущая версия не найдена".into());
    }
    store(root, "active.json", &serde_json::to_vec(&previous)?)?;
    store(root, "previous.json", &serde_json::to_vec(&active)?)
}
fn store(root: &Path, name: &str, data: &[u8]) -> R<()> {
    let tmp = root.join(format!("{}.tmp", rand::random::<u64>()));
    fs::write(&tmp, data)?;
    fs::rename(tmp, root.join(name))?;
    Ok(())
}
fn load(p: PathBuf) -> V {
    serde_json::from_slice(&fs::read(p).unwrap_or_default()).unwrap_or(V::Null)
}
fn save(root: &Path, p: &V) -> R<()> {
    let schema: V = serde_json::from_str(include_str!("../options.json"))?;
    let mut lines = vec![];
    for (k, v) in p.as_object().ok_or("Параметры")? {
        if !schema[k].as_array().is_some_and(|a| a.contains(v)) {
            return Err("Неизвестное значение".into());
        }
        if k.starts_with("neural_rendering_") && p["neural_rendering"] != "on" { continue }
        lines.push(format!("{} = {}", k, v.as_str().ok_or("Значение")?))
    }
    store(root, "settings.ini", lines.join("\r\n").as_bytes())?;
    store(root, "profile.json", &serde_json::to_vec(p)?)
}
#[cfg(windows)]
fn open(s: &str) -> R<()> {
    #[link(name = "shell32")]
    extern "system" {
        fn ShellExecuteW(
            hwnd: isize,
            op: *const u16,
            file: *const u16,
            args: *const u16,
            dir: *const u16,
            show: i32,
        ) -> isize;
    }
    let wide: Vec<_> = s.encode_utf16().chain([0]).collect();
    let null = std::ptr::null();
    if unsafe { ShellExecuteW(0, null, wide.as_ptr(), null, null, 1) } <= 32 {
        return Err("Не удалось открыть окно".into());
    }
    Ok(())
}
#[cfg(windows)]
fn desktop(url: String, job: Arc<Mutex<V>>, updates: Job) -> R<()> {
    use tao::{dpi::LogicalSize,event::{Event,WindowEvent},event_loop::{ControlFlow,EventLoop},window::WindowBuilder};
    let events = EventLoop::new();
    let proxy=events.create_proxy();
    let (tx,rx)=std::sync::mpsc::channel::<String>();
    let icon=tao::window::Icon::from_rgba(include_bytes!(concat!(env!("OUT_DIR"),"/icon.rgba")).to_vec(),64,64)?;
    let window = WindowBuilder::new().with_title("HUILOV    /    Graphite")
        .with_decorations(false).with_resizable(true).with_window_icon(Some(icon))
        .with_inner_size(LogicalSize::new(1180.,760.)).with_min_inner_size(LogicalSize::new(810.,540.))
        .build(&events)?;
    let origin = url.split('#').next().unwrap().to_owned();
    let web = wry::WebViewBuilder::new()
        .with_navigation_handler(move |dest| {
            if dest == "about:blank" || dest.starts_with(&origin) { return true }
            if ["https://github.com/","https://t.me/","https://portwatch-vi.xyz/","https://git.gtahub.st/"].iter().any(|s|dest.starts_with(s)) {
                let _ = open(&dest);
            }
            false
        })
        .with_ipc_handler(move |req|{
            let _=tx.send(req.body().to_string());
            let _=proxy.send_event(());
        })
        .with_url(&url)
        .build(&window)?;
    events.run(move |event,_,flow| {
        let _keep = (&web,&window);
        *flow = ControlFlow::Wait;
        let mut close=matches!(event,Event::WindowEvent{event:WindowEvent::CloseRequested,..});
        if let Event::UserEvent(())=event {
            while let Ok(cmd)=rx.try_recv(){
                match cmd.as_str(){
                    "test0"|"test1"|"test2" if std::env::var_os("GRAPHITE_SMOKE").is_some()=>{
                        let (w,h)=match cmd.as_str(){"test0"=>(820.,550.),"test1"=>(1040.,700.),_=>(1440.,900.)};
                        window.set_inner_size(LogicalSize::new(w,h));
                    },
                    "min"=>window.set_minimized(true),
                    "max"=>window.set_maximized(!window.is_maximized()),
                    "close"=>close=true,
                    "drag"=>{let _=window.drag_window();},
                    "resize1"|"resize2"|"resize3"|"resize4"|"resize5"|"resize6"|"resize7"|"resize8" if !window.is_maximized()=>{
                        use tao::platform::windows::WindowExtWindows;
                        #[link(name="user32")]
                        extern "system" {fn ReleaseCapture()->i32;fn PostMessageW(hwnd:isize,msg:u32,wparam:usize,lparam:isize)->i32;}
                        unsafe{ReleaseCapture();PostMessageW(window.hwnd() as isize,0x0112,0xf000+(cmd.as_bytes()[6]-b'0') as usize,0);}
                    }
                    _=>{}
                }
            }
        }
        if let Event::WindowEvent{event:WindowEvent::Resized(_),..}=event {
            let _=web.evaluate_script(if window.is_maximized(){"document.body?.classList.add('maximized')"}else{"document.body?.classList.remove('maximized')"});
        }
        if close {
            if job.lock().unwrap()["busy"] == true || updates.lock().unwrap()["installing"]==true {
                let _ = web.evaluate_script("note('Дождитесь завершения установки или отмените её в разделе Сборки')");
            } else { *flow=ControlFlow::Exit }
        }
    })
}

mod gpu;
mod updates;
mod profiles;
mod catalog;
mod custom;
mod local;
mod paths;
fn main() -> R<()> {
    let base = PathBuf::from(
        std::env::var_os(if cfg!(windows) {
            "LOCALAPPDATA"
        } else {
            "HOME"
        })
        .ok_or("Home")?,
    )
    .join("HuilovRust");
    fs::create_dir_all(&base)?;
    let mut initial=vec![V::Null;8];
    initial.extend(custom::catalogue(&base)?);initial.push(V::Null);
    let state = Arc::new(Mutex::new(initial));
    let lookup=Arc::new(Mutex::new(json!({})));
    let job = Arc::new(Mutex::new(json!({})));
    catalog::init(&base);
    let updater=updates::Updater::start(base.clone(),std::env::var_os("GRAPHITE_SMOKE").is_some());
    let ui_updates=updater.state.clone();
    let found=Arc::new(Mutex::new(V::Null));
    let next=found.clone();
    if std::env::var_os("GRAPHITE_SMOKE").is_none(){let home=base.clone();thread::spawn(move||{let files=local::discover(&home);*next.lock().unwrap()=files;});}
    let mut picked:Option<(usize,PathBuf)>=None;
    let mut probes=Vec::new();
    for i in (0..8).chain([SUSPECT]) {
        let (tx,rx)=std::sync::mpsc::sync_channel::<()>(1);
        probes.push(tx);
        let shared = state.clone();
        let data=base.clone();
        thread::spawn(move || {
            let mut manual=false;let mut last=None;
            loop{
                let a=catalog::probe(i,&data,manual,&mut last);
                shared.lock().unwrap()[i]=a;
                manual=match rx.recv_timeout(Duration::from_secs(3600)){
                    Ok(())=>true,
                    Err(std::sync::mpsc::RecvTimeoutError::Timeout)=>false,
                    Err(std::sync::mpsc::RecvTimeoutError::Disconnected)=>break
                };
            }
        });
    }
    let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
    let hostport = server.server_addr().to_string();
    let token = format!("{:032x}", rand::random::<u128>());
    let url = format!("http://{hostport}/#{token}");
    #[cfg(not(windows))]
    println!("{url}");
    let ui_job = job.clone();
    let mut serve = move || -> R<()> {
    let html = include_str!("../index.html")
        .replace("<!--art-->", include_str!("../art"))
        .replace("/*paint*/", include_str!("../paint"))
        .replace("SCHEMA_JSON", include_str!("../options.json"))
        .replace("PROJECTS_JSON", include_str!("../projects.json"))
        .replace("RU_JSON", include_str!("../ru.json"));
    let smoke=std::env::var_os("GRAPHITE_SMOKE").is_some();
    let html=if smoke {html.replace("page(3);poll();", "page(3);smokeTest();poll();")} else {html};
    loop {
        let Some(mut req) = server.recv_timeout(Duration::from_secs(300))? else {
            if cfg!(windows) || job.lock().unwrap()["busy"] == true {
                continue;
            }
            break;
        };
        let header = |key: &'static str| {
            req.headers()
                .iter()
                .find(|h| h.field.equiv(key))
                .map(|h| h.value.as_str())
                .unwrap_or("")
        };
        if header("Host") != hostport {
            continue;
        }
        let get = req.method() == &tiny_http::Method::Get;
        let auth = header("X-Session") == token && header("Origin") == format!("http://{hostport}");
        let mut run = || -> R<V> {
            if !auth {
                return Err("Сессия".into());
            }
            let b: V = serde_json::from_reader(req.as_reader().take(100000))?;
            let i = b["id"].as_u64().unwrap_or(0) as usize;
            if i > SUSPECT {
                return Err("Неверный проект".into());
            }
            let root = base.join(i.to_string());
            let active = |n: usize| load(base.join(n.to_string()).join("active.json"));
            let key=b["kind"].as_str().unwrap_or("");
            match b["action"].as_str().unwrap_or("") {
                "smoke_failed" if smoke=>{
                    fs::write("smoke-failure.txt",b["reason"].as_str().unwrap_or("WebView2 test failed"))?;
                    std::process::exit(2)
                },
                "smoke" if smoke => std::process::exit(0),
                #[cfg(windows)]
                "choose_local"=>{
                    picked=local::choose(i,b["exe"]==true)?.map(|p|(i,p));
                    return Ok(json!({"path":picked.as_ref().map(|v|&v.1)}))
                }
                "bind_local"=>{
                    let path=b["path"].as_str().ok_or("Нет пути")?;
                    let chosen=picked.as_ref().is_some_and(|(n,p)|*n==i&&p==Path::new(path));
                    let known=found.lock().unwrap()[i].as_array().is_some_and(|v|v.iter().any(|p|p==path));
                    if !chosen&&!known{return Err("Выберите путь повторно".into())}
                    local::bind(&base,i,Path::new(path))?;profiles::clear(&base,i)?;picked=None;
                }
                "unbind_local"=>{local::unlink(&base,i)?;profiles::clear(&base,i)?;},
                #[cfg(windows)]
                "open_local"|"play_local"=>{
                    let link=local::reference(&base,i);
                    if link["exists"]!=true||link["path"]!=b["path"]{return Err("Сборка перемещена. Обновите путь".into())}
                    let path=Path::new(link["path"].as_str().ok_or("Нет пути")?);
                    let dir=path.parent().ok_or("Нет папки")?;
                    if b["action"]=="open_local"{open(&dir.to_string_lossy())?;}else{if load(base.join(format!("sync-{i}.json")))["file"].is_string(){let _=profiles::sync(&base,i);}Command::new(path).current_dir(dir).spawn()?;}
                }
                "scan_local"=>{
                    if !found.lock().unwrap().is_null(){
                     *found.lock().unwrap()=V::Null;
                     let next=found.clone();let home=base.clone();thread::spawn(move||{let files=local::discover(&home);*next.lock().unwrap()=files;});
                    }
                }
                "refresh" if i<8||i==SUSPECT=>{
                    state.lock().unwrap()[i]=V::Null;
                    let _=probes[if i==SUSPECT{8}else{i}].try_send(());
                }
                "self_check"=>updater.check(b["install"]==true)?,
                "progress"=>return Ok(job.lock().unwrap().clone()),
                "status" => {
                    let latest=state.lock().unwrap().clone();
                    let count=latest.len();
                    return Ok(
                        json!({"linked":(0..count).map(|k|if (8..SUSPECT).contains(&k)&&latest[k].is_null(){V::Null}else{local::reference(&base,k)}).collect::<Vec<_>>(),"found":found.lock().unwrap().clone(),"graphite":updater.state.lock().unwrap().clone(),"latest":&latest[..count],"previous":(0..count).map(|k|(!(8..SUSPECT).contains(&k)||!latest[k].is_null())&&base.join(k.to_string()).join("previous.json").is_file()).collect::<Vec<_>>(),"active":(0..count).map(|k|if (8..SUSPECT).contains(&k)&&latest[k].is_null(){V::Null}else{active(k)}).collect::<Vec<_>>(),"job":job.lock().unwrap().clone()}),
                    )
                }
                "folders"=>return Ok(json!({"paths":paths::folders(&base),"chosen":paths::selected(&base)})),
                "apply_config"=>paths::apply(&base,&b["options"])?,
                "reset_folder"=>paths::switch(&base,key,None)?,
                #[cfg(windows)]
                "choose_folder"=>{
                    let d=rfd::FileDialog::new().set_title("Graphite · Выберите путь");
                    let pick=match key{
                        "core"=>d.add_filter("Приложение",&["exe"]).pick_file(),
                        "bindings"=>d.pick_file(),
                        _=>d.pick_folder()
                    };
                    if let Some(p)=pick{paths::switch(&base,key,Some(p))?}else{return Ok(json!({"cancelled":true}))}
                }
                #[cfg(windows)]
                "show_folder"=>paths::browse(&base,key)?,
                "library"=>return paths::list(&base,key),
                "toggle_mod"=>paths::toggle(&base,key,b["name"].as_str().ok_or("Нет имени")?)?,
                #[cfg(windows)]
                "show_root"=>{
                    let dir=paths::installed(&root,&active(i))?;
                    open(&dir.to_string_lossy())?;
                }
                #[cfg(windows)]
                "remove"=>{
                    if job.lock().unwrap()["busy"]==true{return Err("Дождитесь завершения установки".into())}
                    let a=active(i);
                    let _=paths::installed(&root,&a)?;
                    if a["hash"]!=b["hash"]||root.canonicalize()?.parent()!=Some(base.canonicalize()?.as_path())||fs::symlink_metadata(&root)?.file_type().is_symlink(){return Err("Папка изменилась".into())}
                    let actual=root.canonicalize()?;
                    let ext=local::reference(&base,i);
                    if ext["path"].as_str().and_then(|s|Path::new(s).canonicalize().ok()).is_some_and(|p|p.starts_with(&actual)){
                        return Err("Внутри находится подключённая копия. Сначала отвяжите путь".into())
                    }
                    for v in paths::selected(&base).as_object().unwrap().values(){
                        if v.as_str().and_then(|s|Path::new(s).canonicalize().ok()).is_some_and(|p|p.starts_with(&actual)){
                            return Err("Внутри сборки есть выбранные пути. Сохраните данные и отвяжите пути перед удалением".into())
                        }
                    }
                    trash::delete(&root)?;profiles::clear(&base,i)?;
                    *job.lock().unwrap()=json!({});
                }
                "lookup"=>{
                    let url=b["url"].as_str().ok_or("Нет адреса")?.to_owned();
                    let mut q=lookup.lock().unwrap();
                    if q["busy"]==true{return Err("Идёт проверка ссылки".into())}
                    *q=json!({"busy":true});
                    let task=lookup.clone();
                    thread::spawn(move||{
                        let result=match custom::choices(&url){
                            Ok(list)=>json!({"choices":list}),
                            Err(e)=>json!({"message":e.to_string()})
                        };
                        *task.lock().unwrap()=result;
                    });
                }
                "lookup_result"=>return Ok(lookup.lock().unwrap().clone()),
                "add_source"=>{
                    let q=lookup.lock().unwrap();
                    let package=q["choices"].as_array().and_then(|a|a.iter().find(|v|v["url"]==b["url"]&&v["hash"]==b["hash"])).ok_or("Проверьте ссылку ещё раз")?.clone();
                    custom::validate(&package)?;
                    let mut list=custom::catalogue(&base)?;
                    if list.iter().any(|p|p["url"]==package["url"]){return Err("Ссылка уже есть в каталоге".into())}
                    let slot=list.iter().enumerate().position(|(n,v)|v.is_null()&&!base.join((8+n).to_string()).exists()).ok_or("Нет свободных мест для ссылок")?;
                    list[slot]=package.clone();custom::persist(&base,&list)?;
                    state.lock().unwrap()[8+slot]=package;
                }
                "forget" if (8..SUSPECT).contains(&i)=>{
                    if !local::reference(&base,i).is_null(){return Err("Сначала отвяжите внешнюю папку".into())}
                    if (root.exists()&&fs::read_dir(&root)?.next().is_some())||job.lock().unwrap()["busy"]==true{return Err("Сначала удалите установленную сборку или дождитесь окончания загрузки".into())}
                    let mut list=custom::catalogue(&base)?;
                    if root.is_dir(){fs::remove_dir(&root)?}
                    list[i-8]=V::Null;custom::persist(&base,&list)?;
                    state.lock().unwrap()[i]=V::Null;
                }
                "preferences" if b["prefs"].is_object()=>store(&base,"ui.json",&serde_json::to_vec(&b["prefs"])?)?,
                "profile" => return Ok(json!({"prefs":load(base.join("ui.json")),"adapters":gpu::adapters(),"p":load(paths::profile(&base).join("profile.json"))})),
                "save" => {
                    save(&paths::profile(&base), &b["profile"])?;
                    let mut reports=json!({});
                    for n in 0..=SUSPECT{
                       if active(n)["hash"].is_string()||local::reference(&base,n)["exists"]==true{
                          reports[n.to_string()]=profiles::sync(&base,n);
                       }
                    }
                    return Ok(json!({"reports":reports}))
                }
                "sync_config"=>{
                   match key{
                    "pause"=>profiles::select(&base,i,None)?,
                    "auto"=>profiles::clear(&base,i)?,
                    #[cfg(windows)]
                    "choose"=>{
                     let pick=rfd::FileDialog::new().set_title("Активный конфиг сборки · при сохранении он будет обновлён").add_filter("Настройки",&["ini","toml","json"]).pick_file();
                     if let Some(path)=pick{profiles::select(&base,i,Some(&path))?}else{return Ok(json!({"cancelled":true}))}
                    },
                    _=>{}
                   }
                   return Ok(profiles::sync(&base,i))
                }
                "folder" => {
                    #[cfg(windows)]
                    paths::browse(&base,"profile")?;
                }
                "cancel" => {
                    let mut j = job.lock().unwrap();
                    if j["busy"] == true && j["id"] == i && j["phase"]!="Завершение" {
                        j["cancel"] = json!(true);
                    }
                }
                "rollback" if cfg!(windows) => {
                    if job.lock().unwrap()["busy"] == true {
                        return Err("Идёт установка".into());
                    }
                    rollback(&root)?;
                }
                "install" if cfg!(windows) => {
                    let a = state.lock().unwrap()[i].clone();
                    let pinned = b["pinned"] == true && hub(i);
                    if a["fallback"].is_string() && active(i)["hash"].is_string(){return Err("Для обновления дождитесь свежих данных GitHub".into())}
                    if !pinned && (!a["hash"].is_string() || b["hash"] != a["hash"]) {
                        return Err("Обновите каталог".into());
                    }
                    let mut lock = job.lock().unwrap();
                    if lock["busy"] == true {
                        return Err("Дождитесь завершения установки".into());
                    }
                    *lock = json!({"busy":true,"id":i,"phase":"Подключение"});
                    drop(lock);
                    let shared = job.clone();let home=base.clone();
                    thread::spawn(move || {
                        let result = (|| -> R<()> {
                            let version = if pinned { release(i, true)? } else { a };
                            install(i, &root, &version, &shared)
                        })();
                        let report=if result.is_ok(){profiles::sync(&home,i)}else{V::Null};
                        *shared.lock().unwrap() = json!({"id":i,"report":report,"message":result.err().map(|e|e.to_string()).unwrap_or("Установлено".into())});
                    });
                }
                "play" if cfg!(windows) => {
                    let a = active(i);
                    let h = a["hash"]
                        .as_str()
                        .filter(|x| valid(x))
                        .ok_or("Нет версии")?;
                    let dir = root.join(h).canonicalize()?;
                    let name = if let Some(v) = a["exe"].as_str() {
                        v.to_owned()
                    } else if let Some(apps)=a["apps"].as_array(){
                        apps.iter().find(|n|**n==b["exe"]).and_then(V::as_str).ok_or("Выберите приложение")?.to_owned()
                    } else {
                        fs::read_to_string(dir.join("graphite-entry"))
                            .map_err(|_| "Откройте папку сборки")?
                    };
                    let exe = dir.join(name).canonicalize()?;
                    if !dir.starts_with(root.canonicalize()?)
                        || !exe.starts_with(&dir)
                        || exe
                            .extension()
                            .is_none_or(|e| !e.eq_ignore_ascii_case("exe"))
                    {
                        return Err("Неверный путь".into());
                    }
                    let report=profiles::sync(&base,i);
                    Command::new(&exe)
                        .current_dir(exe.parent().unwrap())
                        .spawn()?;
                    return Ok(json!({"report":report}))
                }
                _ => return Err("Только для Windows".into()),
            }
            Ok(json!({"ok":true}))
        };
        let (body, mime) = if get {
            (html.clone(), "text/html")
        } else {
            (
                run()
                    .unwrap_or_else(|e| json!({"error":e.to_string()}))
                    .to_string(),
                "application/json",
            )
        };
        let _ = req.respond(
            tiny_http::Response::from_string(body)
                .with_header(
                    format!("Content-Type: {mime}; charset=utf-8")
                        .parse::<tiny_http::Header>()
                        .unwrap(),
                )
                .with_header(
                    "X-Frame-Options: DENY"
                        .parse::<tiny_http::Header>()
                        .unwrap(),
                ),
        );
    }
    Ok(())
    };
    #[cfg(windows)]
    {
        thread::spawn(move || { let _ = serve(); });
        desktop(url, ui_job,ui_updates)
    }
    #[cfg(not(windows))]
    { let _ = ui_job; serve() }
}

#[cfg(test)]
mod downloads {
    use super::*;
    #[test]
    fn downloaded_bytes_must_match_and_cancel_preserves_status() {
        let root = std::env::temp_dir().join(format!("huilov-{}",rand::random::<u64>()));
        fs::create_dir(&root).unwrap();
        let job = Arc::new(Mutex::new(json!({})));
        let bytes = b"test";
        let h = format!("{:x}",Sha256::digest(bytes));
        assert!(checked_download(&bytes[..],&root.join("ok"),&h,4,&job).is_ok());
        assert_eq!(job.lock().unwrap()["done"],4);
        assert!(checked_download(&bytes[..],&root.join("short"),&h,5,&job).is_err());
        assert!(checked_download(&bytes[..],&root.join("bad"),&"0".repeat(64),4,&job).is_err());
        job.lock().unwrap()["cancel"]=json!(true);
        assert!(checked_download(&bytes[..],&root.join("stop"),&h,4,&job).is_err());
        fs::remove_dir_all(root).unwrap();
    }
    #[test]
    fn reversible_switch_requires_installed_version(){
        let root=std::env::temp_dir().join(format!("graphite-{}",rand::random::<u64>()));
        fs::create_dir(&root).unwrap();
        for (name,n) in [("active.json","a"),("previous.json","b")]{
            store(&root,name,&serde_json::to_vec(&json!({"hash":n.repeat(64)})).unwrap()).unwrap();
        }
        assert!(rollback(&root).is_err());
        for n in ["a","b"]{fs::create_dir(root.join(n.repeat(64))).unwrap()}
        rollback(&root).unwrap();assert_eq!(load(root.join("active.json"))["hash"],"b".repeat(64));
        rollback(&root).unwrap();assert_eq!(load(root.join("active.json"))["hash"],"a".repeat(64));
        fs::remove_dir_all(root).unwrap();
    }
}
