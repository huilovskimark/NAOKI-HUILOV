//! Trusted release metadata for installs when GitHub cannot answer the version check.
//! Never used by the self-updater. A fallback is not proof of a newer version.
use super::*;
use std::sync::atomic::{AtomicU64,Ordering};
use std::sync::OnceLock;
static RESUME:AtomicU64=AtomicU64::new(0);
static HOME:OnceLock<PathBuf>=OnceLock::new();
static CHANNEL:Mutex<Option<(u64,V)>>=Mutex::new(None);
pub fn now()->u64{std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_secs()}
pub fn init(base:&Path){
 let _=HOME.set(base.to_owned());
 if let Some(t)=load(base.join("github-pause.json")).as_u64().filter(|t|*t<=now()+86400){
  RESUME.store(t,Ordering::SeqCst)
 }
}
fn wait_text(t:u64)->String{
 format!("Лимит GitHub API · повторите через {} мин.",t.saturating_sub(now()).div_ceil(60).max(1))
}
pub fn allow(url:&str)->R<()>{
 if url.starts_with("https://api.github.com/"){
  let t=RESUME.load(Ordering::SeqCst);
  if t>now(){return Err(wait_text(t).into())}
 }
 Ok(())
}
fn quota(n:u16,r:&ureq::Response,ts:u64)->Option<u64>{
 if !matches!(n,403|429){return None}
 let retry=r.header("Retry-After").and_then(|s|s.parse::<u64>().ok());
 let empty=r.header("X-RateLimit-Remaining")==Some("0");
 if !empty&&retry.is_none()&&n!=429{return None}
 let reset=if empty{r.header("X-RateLimit-Reset").and_then(|s|s.parse::<u64>().ok()).unwrap_or(0)}else{0};
 Some(reset.max(ts.saturating_add(retry.unwrap_or(if reset>ts{1}else{60}))).min(ts+86400))
}
pub fn failure(url:&str,n:u16,r:&ureq::Response)->String{
 if url.starts_with("https://api.github.com/"){
  if let Some(t)=quota(n,r,now()){
   let until=RESUME.fetch_max(t,Ordering::SeqCst).max(t);
   if let Some(base)=HOME.get(){let _=store(base,"github-pause.json",until.to_string().as_bytes());}
   return format!("HTTP {n} · {}",wait_text(until))
  }
  if n==403{return "GitHub API отклонил проверку (HTTP 403) · причина не указана".into()}
 }
 format!("Сервер вернул HTTP {n}")
}
// HUILOV and Graphite use the same feed. One in-flight request per client.
pub fn channel()->R<V>{
 let mut cache=CHANNEL.lock().map_err(|_|"Ошибка чтения канала")?;
 if let Some((stamp,list))=&*cache{if now().saturating_sub(*stamp)<25{return Ok(list.clone())}}
 let list:V=serde_json::from_slice(&get(7,format!("https://api.github.com/repos/{}/releases?per_page=40",REPOS[7]),8_000_000)?)?;
 if !list.is_array(){return Err("Неизвестный формат канала GitHub".into())}
 *cache=Some((now(),list.clone())); Ok(list)
}
fn snapshot(i:usize)->Option<V>{
 if hub(i)||(8..SUSPECT).contains(&i)||i>SUSPECT{return None}
 let items:Vec<V>=serde_json::from_str(include_str!("../catalog.json")).ok()?;
 let j=items.into_iter().find(|j|j["repo"]==repository(i))?;
 parse_release(i,&j).ok()
}
fn recover(i:usize,err:String,last:Option<&V>)->V{
 if !hub(i)&&(err.contains("HTTP 403")||err.contains("HTTP 429")||err.contains("Лимит GitHub API")||err=="Источник недоступен"||err.contains("HTTP 5")){
  if let Some(mut a)=last.cloned().or_else(||snapshot(i)){
   a["fallback"]=json!(if last.is_some(){"Последняя проверенная версия"}else{"Встроенный каталог"});
   a["warning"]=json!(err);return a
  }
 }
 json!({"error":err})
}
pub fn probe(i:usize,base:&Path,manual:bool,last:&mut Option<V>)->V{
 let file=format!("catalog-{i}.json");
 // A disk entry is only a timestamp and a fingerprint. Do not use URLs from disk.
 if !manual && i!=7 && !hub(i) {
  let recent=load(base.join(&file));
  if recent["checked"].as_u64().is_some_and(|t|t<=now()&&now().saturating_sub(t)<900){
   if let Some(mut a)=snapshot(i).filter(|a|a["hash"]==recent["hash"]&&a["tag"]==recent["tag"]){
    a["checked"]=recent["checked"].clone();*last=Some(a.clone());return a
   }
  }
 }
 match release(i,false){
  Ok(mut a)=>{
   a["checked"]=json!(now());
   if !hub(i)&&i!=7{
    let stamp=json!({"checked":a["checked"],"hash":a["hash"],"tag":a["tag"]});
    let _=store(base,&file,stamp.to_string().as_bytes());
   }
   *last=Some(a.clone());a
  }
  Err(e)=>recover(i,e.to_string(),last.as_ref())
 }
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn api_denial_has_a_checked_install_option(){
  for i in [0,1,2,3,6,7,SUSPECT]{
   let a=recover(i,"HTTP 403".into(),None);
   assert_eq!(a["fallback"],"Встроенный каталог");
   assert!(a["hash"].as_str().is_some_and(valid));
   assert!(a["url"].as_str().unwrap().starts_with(&format!("{}/releases/download/",host(i))));
   assert!(recover(i,"Нет SHA-256".into(),None)["hash"].is_null());
   assert!(recover(i,"HTTP 404".into(),None)["hash"].is_null());
  }
  assert_eq!(snapshot(0).unwrap()["tag"],"v0.8.1");
  assert!(snapshot(4).is_none()&&snapshot(5).is_none());
 }
 #[test]fn distinguishes_limit_from_forbidden(){
  let limited:ureq::Response="HTTP/1.1 403 Forbidden\r\nX-RateLimit-Remaining: 0\r\nX-RateLimit-Reset: 300\r\n\r\n".parse().unwrap();
  assert_eq!(quota(403,&limited,100),Some(300));
  let retry:ureq::Response="HTTP/1.1 429 Too Many Requests\r\nRetry-After: 45\r\n\r\n".parse().unwrap();
  assert_eq!(quota(429,&retry,100),Some(145));
  assert_eq!(quota(403,&ureq::Response::new(403,"Forbidden","").unwrap(),100),None);
 }
 #[test]fn local_cache_never_supplies_url(){
  let tmp=std::env::temp_dir().join(format!("Graphite-cache-{}",rand::random::<u64>()));
  fs::create_dir_all(&tmp).unwrap();
  let mut v=snapshot(0).unwrap();v["checked"]=json!(now());v["url"]=json!("https://example.org/wrong");
  store(&tmp,"catalog-0.json",v.to_string().as_bytes()).unwrap();
  let mut last=None;let a=probe(0,&tmp,false,&mut last);
  assert_eq!(a["url"],snapshot(0).unwrap()["url"]);
  assert_eq!(recover(0,"HTTP 429".into(),last.as_ref())["fallback"],"Последняя проверенная версия");
  fs::remove_dir_all(tmp).unwrap();
 }
}
