use super::*;
pub const KEYS:[&str;8]=["game","core","data","cache","bindings","mods","extra","profile"];
pub fn selected(base:&Path)->V{
 let v=load(base.join("folders.json"));if v.is_object(){v}else{json!({})}
}
fn path(v:&V,k:&str)->Option<PathBuf>{
 v[k].as_str().filter(|s|!s.starts_with("\\\\")&&!s.starts_with("//")).map(PathBuf::from).filter(|p|p.is_absolute())
}
pub fn installed(root:&Path,a:&V)->R<PathBuf>{
 let dir=root.join(a["hash"].as_str().filter(|h|valid(h)).ok_or("Сначала установите сборку")?);
 if !dir.is_dir()||dir.canonicalize()?.parent()!=Some(root.canonicalize()?.as_path()){return Err("Папка сборки недоступна".into())}
 Ok(dir)
}
fn config_path(dir:&Path)->PathBuf{
 let f=dir.join("launcher-config.json");
 if f.exists()||dir.join("vodka-portable.txt").exists(){return f}
 let legacy=PathBuf::from("F:/UserData/larp-launcher/launcher-config.json");
 if legacy.is_file(){return legacy}
 std::env::var_os("APPDATA").map(PathBuf::from).unwrap_or_else(||dir.to_owned()).join("app.huilov.graphite/launcher-config.json")
}
pub fn folders(base:&Path)->V{
 let root=base.join("7");
 let dir=installed(&root,&load(root.join("active.json"))).ok().or_else(||{
 let link=local::reference(base,7);
 if link["exists"]!=true{return None}
 Some(Path::new(link["path"].as_str()?).parent()?.to_owned())
 });
 let mut v=selected(base);
 if let Some(d)=dir {
  let f=config_path(&d);let cfg=load(f.clone());
  let p=&cfg["paths"];
  for (key,name) in [("game","gameDir"),("core","larpExe"),("cache","cacheDir"),("bindings","bindings"),("data","dataDir"),("extra","modsDir")]{
   if v[key].is_null(){if let Some(x)=path(p,name){v[key]=json!(x)}}
  }
  if selected(base)["core"].is_null()&&d.join("huilov-core.exe").is_file(){v["core"]=json!(d.join("huilov-core.exe"))}else if v["core"].is_null(){v["core"]=json!(d.join("vodka.exe"))}
  if v["data"].is_null(){v["data"]=json!(d.join("data"))}
  v["config"]=json!(f);
  v["autoRuntimes"]=cfg["launch"]["autoRuntimes"].clone();
  v["minimize"]=cfg["launch"]["autoMinimize"].clone();
  v["remember"]=cfg["rememberWindowState"].clone();
  v["language"]=cfg["language"].clone();
 }
 if v["profile"].is_null(){v["profile"]=json!(base)}
 if v["mods"].is_null(){if let Some(core)=path(&v,"core"){if let Some(parent)=core.parent(){v["mods"]=json!(parent.join("mods"))}}}
 if let Some(data)=path(&v,"data"){v["saves"]=json!(data.join("7952987A/saves"));v["ini"]=json!(data.join("7952987A/settings.ini"))}
 v
}
pub fn switch(base:&Path,key:&str,new:Option<PathBuf>)->R<()>{
 if !KEYS.contains(&key){return Err("Неизвестная папка".into())}
 let mut v=selected(base);
 if let Some(p)=new{
  if !p.is_absolute()||p.to_string_lossy().starts_with("\\\\")||!p.exists(){return Err("Выберите локальный путь".into())}
  if key=="core"&&!p.extension().is_some_and(|s|s.eq_ignore_ascii_case("exe")){return Err("Выберите EXE ядра".into())}
  if key=="profile"&&p!=base&&(p.join("settings.ini").exists()||p.join("profile.json").exists()){
   return Err("Для экспорта выберите пустую папку без settings.ini и profile.json".into())
  }
  v[key]=json!(p);
 }else{v.as_object_mut().unwrap().remove(key);}
 store(base,"folders.json",&serde_json::to_vec(&v)?)
}
pub fn profile(base:&Path)->PathBuf{path(&selected(base),"profile").unwrap_or_else(||base.to_owned())}
pub fn resolve(base:&Path,key:&str)->R<PathBuf>{
 if !KEYS.contains(&key)&&key!="saves"{return Err("Неизвестный путь".into())}
 path(&folders(base),key).ok_or("Путь ещё не выбран".into())
}
pub fn apply(base:&Path,opts:&V)->R<()>{
 let config=path(&folders(base),"config").ok_or("Установите HUILOV и запустите его один раз")?;
 let bytes=fs::read(&config).map_err(|_|"Сначала откройте и закройте встроенный лаунчер HUILOV")?;
 let mut cfg:V=serde_json::from_slice(&bytes)?;
 if !cfg["paths"].is_object()||!cfg["launch"].is_object(){return Err("Неизвестный формат настроек HUILOV".into())}
 let selected=selected(base);
 for (k,key) in [("game","gameDir"),("core","larpExe"),("data","dataDir"),("cache","cacheDir"),("bindings","bindings"),("extra","modsDir")]{
  if let Some(p)=path(&selected,k){
   if !p.exists(){return Err(format!("Путь недоступен — {}",p.display()).into())}
   cfg["paths"][key]=json!(p);
  }
 }
 for (key,name) in [("minimize","autoMinimize"),("autoRuntimes","autoRuntimes")]{
  if opts[key].is_boolean(){cfg["launch"][name]=opts[key].clone()}
 }
 if opts["remember"].is_boolean(){cfg["rememberWindowState"]=opts["remember"].clone()}
 if matches!(opts["language"].as_str(),Some("ru"|"en")){cfg["language"]=opts["language"].clone()}
 let parent=config.parent().ok_or("Нет папки настроек")?;
 if fs::read(&config)?!=bytes{return Err("Конфигурация изменилась. Закройте HUILOV".into())}
 store(parent,"launcher-config.graphite.bak",&bytes)?;
 store(parent,"launcher-config.json",&serde_json::to_vec_pretty(&cfg)?)
}
#[cfg(windows)]
pub fn browse(base:&Path,key:&str)->R<()>{
 let p=resolve(base,key)?;
 let dir=if p.is_file(){p.parent().unwrap_or(&p)}else{&p};
 if !dir.is_dir(){return Err("Папка ещё не создана".into())}
 open(&dir.to_string_lossy())
}
pub fn list(base:&Path,kind:&str)->R<V>{
 if !matches!(kind,"saves"|"mods"|"extra"){return Err("Раздел".into())}
 let folder=resolve(base,kind)?;
 if !folder.is_dir(){return Ok(json!({"path":folder,"exists":false,"items":[]}))}
 let mut items=vec![];
 for item in fs::read_dir(&folder)?.take(1001) {
  let e=item?;
  let meta=e.metadata()?;
  items.push(json!({"name":e.file_name().to_string_lossy(),"folder":meta.is_dir(),"size":meta.len(),"time":meta.modified().ok().and_then(|x|x.duration_since(std::time::UNIX_EPOCH).ok()).map(|d|d.as_secs())}));
 }
 Ok(json!({"path":folder,"exists":true,"items":items}))
}
pub fn toggle(base:&Path,kind:&str,name:&str)->R<()>{
 if !matches!(kind,"mods"|"extra")||name.contains(['/', '\\',':'])||name.starts_with('.')||name.len()>240{return Err("Недопустимое имя".into())}
 let lower=name.to_ascii_lowercase();
 let suffix=if lower.ends_with(".disabled"){9}else if lower.ends_with(".off"){4}else{0};
 let plain=&name[..name.len()-suffix];
 if !["dll","asi"].iter().any(|ext|Path::new(plain).extension().is_some_and(|s|s.eq_ignore_ascii_case(ext))){return Err("Только DLL и ASI".into())}
 let folder=resolve(base,kind)?;
 let src=folder.join(name);
 if !fs::symlink_metadata(&src)?.is_file(){return Err("Файл недоступен".into())}
 let dest=if suffix>0{folder.join(plain)}else{folder.join(format!("{plain}.disabled"))};
 if dest.try_exists()?||folder.join(".disabled").join(plain).exists(){return Err("Найдены две копии мода".into())}
 fs::rename(src,dest)?;
 Ok(())
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn library_paths(){
 let root=std::env::temp_dir().join(format!("graphite-test-{}",rand::random::<u64>()));
 fs::create_dir(&root).unwrap();
 switch(&root,"extra",Some(root.clone())).unwrap();
 switch(&root,"data",Some(root.clone())).unwrap();
 assert_eq!(resolve(&root,"saves").unwrap(),root.join("7952987A/saves"));
 fs::write(root.join("sample.asi"),b"mock").unwrap();
 toggle(&root,"extra","sample.asi").unwrap();
 assert!(toggle(&root,"extra","../sample.asi.disabled").is_err());
 toggle(&root,"extra","sample.asi.disabled").unwrap();
 assert_eq!(fs::read(root.join("sample.asi")).unwrap(),b"mock");
 switch(&root,"extra",None).unwrap();assert!(resolve(&root,"extra").is_err());
 fs::remove_dir_all(root).unwrap()
 }
}