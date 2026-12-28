//! Self updates only consume release assets from the project's own GitHub channel.
use super::*;
use std::sync::mpsc::{self, Sender};
const REPO:&str="huilovskimark/NAOKI-HUILOV";
const VERSION:&str=env!("CARGO_PKG_VERSION");
const ASSET:&str="Graphite-Win64.zip";
fn version(v:&str)->Option<[u32;3]>{
 let vals=v.split('.').map(|s|s.parse::<u32>()).collect::<Result<Vec<_>,_>>().ok()?;
 vals.try_into().ok()
}
fn choose(list:&V)->R<V>{
 let mut candidates=vec![];
 for r in list.as_array().ok_or("Некорректный ответ GitHub")?{
  if r["draft"]!=false {continue}
  let Some(tag)=r["tag_name"].as_str() else{continue};
  let Some((v,n))=tag.strip_prefix("graphite-").and_then(|s|s.split_once('-')) else{continue};
  let (Some(ver),Ok(run))=(version(v),n.parse::<u64>()) else{continue};
  if tag!=format!("graphite-{v}-{run}"){continue}
  let Some(assets)=r["assets"].as_array() else{continue};
  if !assets.iter().any(|a|a["name"]=="Graphite-source.zip"){continue}
  let Some(a)=assets.iter().find(|a|a["name"]==ASSET) else{continue};
  let Some(hash)=a["digest"].as_str().and_then(|s|s.strip_prefix("sha256:")).filter(|s|valid(s)) else{continue};
  let url=format!("https://github.com/{REPO}/releases/download/{tag}/{ASSET}");
  let size=a["size"].as_u64().unwrap_or_default();
  if a["browser_download_url"]!=url||!(1..=80_000_000).contains(&size){continue}
  candidates.push(((ver,run),json!({"version":v,"tag":tag,"hash":hash,"url":url,"size":size,"preview":r["prerelease"],"available":ver>version(VERSION).unwrap()})));
 }
 candidates.into_iter().max_by_key(|(k,_)|*k).map(|(_,v)|v).ok_or("Не найден проверяемый релиз Graphite".into())
}
fn latest()->R<V>{
 let r=request_repo(8,format!("https://api.github.com/repos/{REPO}/releases?per_page=40"),REPO)?;
 choose(&serde_json::from_reader(r.into_reader().take(6000000))?)
}
fn extract(zip:fs::File,out:&Path)->R<()>{
 let mut z=zip::ZipArchive::new(zip)?;
 let mut sums=String::new();
 z.by_name("SHA256.txt")?.take(512).read_to_string(&mut sums)?;
 let expected=sums.split_whitespace().next().filter(|s|valid(s)).ok_or("Нет хеша EXE")?;
 let mut file=z.by_name("Graphite.exe")?;
 if file.is_symlink()||!(1024..=120_000_000).contains(&file.size()){return Err("Неверный размер Graphite.exe".into())}
 let mut data=vec![];
 (&mut file).take(120_000_001).read_to_end(&mut data)?;
 if !data.starts_with(b"MZ")||data.len()as u64!=file.size()||format!("{:x}",Sha256::digest(&data))!=expected.to_lowercase(){return Err("Проверка EXE не пройдена".into())}
 let mut f=fs::File::create_new(out)?;
 f.write_all(&data)?;f.sync_all()?;Ok(())
}
fn switch(old:&Path,new:&Path,backup:&Path)->R<()>{
 if backup.exists(){return Err("Место для резервной копии занято".into())}
 fs::rename(old,backup)?;
 if let Err(e)=fs::rename(new,old){
  fs::rename(backup,old).map_err(|_|format!("Копия находится в {}",backup.display()))?;
  return Err(e.into())
 }
 Ok(())
}
fn install_update(asset:&V)->R<()>{
 if asset["available"]!=true{return Err("Нет новой версии".into())}
 let exe=std::env::current_exe()?;
 let dir=exe.parent().ok_or("Нет папки Graphite")?;
 let staging=dir.join(format!("Graphite-update-{:016x}",rand::random::<u64>()));
 fs::create_dir(&staging).map_err(|_|"Нет доступа к папке Graphite. Распакуйте лаунчер в доступную папку.")?;
 let payload=staging.join("package.zip");let next=staging.join("Graphite.exe");
 let backup=staging.join("Graphite.previous.exe");
 let result=(||->R<()>{
  let r=request_repo(8,asset["url"].as_str().ok_or("URL")?.into(),REPO)?;
  let j=Arc::new(Mutex::new(json!({})));
  checked_download(r.into_reader(),&payload,asset["hash"].as_str().ok_or("SHA")?,asset["size"].as_u64().ok_or("Размер")?,&j)?;
  extract(fs::File::open(&payload)?,&next)?;
  switch(&exe,&next,&backup)?;
  Ok(())
 })();
 let _=fs::remove_file(payload);let _=fs::remove_file(next);let _=fs::remove_dir(staging);
 result
}
pub struct Updater{pub state:Job,tx:Sender<bool>}
impl Updater {
 pub fn start(base:PathBuf,smoke:bool)->Self{
  let state=Arc::new(Mutex::new(json!({"current":VERSION,"busy":true})));
  let shared=state.clone();let(tx,rx)=mpsc::channel();
  if !smoke{thread::spawn(move||{
   let mut manual=false;
   loop{
    let auto=load(base.join("ui.json"))["autoUpdate"]!=false;
    {let mut s=shared.lock().unwrap();s["busy"]=json!(true);s["error"]=V::Null;}
    let result=(||->R<V>{
     let asset=latest()?;
     let mut report=json!({"current":VERSION,"latest":asset,"checked":std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)?.as_secs()});
     if (manual||(auto&&load(base.join("ui.json"))["autoUpdate"]!=false))&&asset["available"]==true{
      shared.lock().unwrap()["installing"]=json!(true);
      match install_update(&asset){
       Ok(())=>report["ready"]=json!(true),
       Err(e)=>report["error"]=json!(e.to_string())
      }
     }
     Ok(report)
    })();
    let report=result.unwrap_or_else(|e|json!({"current":VERSION,"error":e.to_string()}));
    let ready=report["ready"]==true;
    *shared.lock().unwrap()=report;
    if ready{break}
    match rx.recv_timeout(Duration::from_secs(3600)){
     Ok(force)=>manual=force,
     Err(mpsc::RecvTimeoutError::Timeout)=>manual=false,
     Err(_)=>break
    }
   }
  });}
  Self{state,tx}
 }
 pub fn check(&self,install:bool)->R<()>{
  let mut s=self.state.lock().unwrap();
  if s["busy"]==true||s["ready"]==true{return Ok(())}
  s["busy"]=json!(true);self.tx.send(install)?;Ok(())
 }
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn select_latest_graphite_only(){
  let tag="graphite-9.10.1-2";
  let a=json!({"draft":false,"tag_name":tag,"assets":[{"name":"Graphite-source.zip"},{"name":ASSET,"browser_download_url":format!("https://github.com/{REPO}/releases/download/{tag}/{ASSET}"),"digest":format!("sha256:{}","a".repeat(64)),"size":1234}]});
  let mut data=json!([{"tag_name":"huilov-core-1-5"},a]);
  assert_eq!(choose(&data).unwrap()["version"],"9.10.1");
  data[1]["assets"][1]["browser_download_url"]=json!("https://example.org/invalid.zip");
  assert!(choose(&data).is_err());
  assert!(version("0.9.0")<version("0.10.0"));
 }
 #[test] fn restore_on_switch_failure(){
  let dir=std::env::temp_dir().join(format!("ui-test-{}",rand::random::<u64>()));
  fs::create_dir(&dir).unwrap();let old=dir.join("old");let new=dir.join("new");let bak=dir.join("bak");
  fs::write(&old,b"original").unwrap();assert!(switch(&old,&new,&bak).is_err());
  assert_eq!(fs::read(&old).unwrap(),b"original");
  fs::write(&new,b"updated").unwrap();switch(&old,&new,&bak).unwrap();
  assert_eq!(fs::read(&bak).unwrap(),b"original");assert_eq!(fs::read(&old).unwrap(),b"updated");fs::remove_dir_all(dir).unwrap()
 }
}