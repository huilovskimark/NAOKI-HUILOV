//! Sync the user's explicit choices only. Keep unrelated entries and the previous bytes.
use super::*;
use std::collections::BTreeSet;
static WRITER:Mutex<()>=Mutex::new(());
fn pref(base:&Path,i:usize)->PathBuf{base.join(format!("sync-{i}.json"))}
pub fn clear(base:&Path,i:usize)->R<()>{let p=pref(base,i);if p.exists(){fs::remove_file(p)?}Ok(())}
pub fn select(base:&Path,i:usize,p:Option<&Path>)->R<()>{
 if let Some(f)=p {
  if !f.is_absolute()||f.to_string_lossy().starts_with("\\\\")||!f.is_file()||!matches!(ext(f).as_str(),"ini"|"json"|"toml"){return Err("Выберите локальный файл INI, JSON или TOML".into())}
  if [base,paths::profile(base).as_path()].iter().any(|d|f.parent()==Some(*d)){return Err("Выберите конфиг сборки, а не профиль Graphite".into())}
 }
 store(base,&format!("sync-{i}.json"),&serde_json::to_vec(&json!({"file":p,"paused":p.is_none()}))?)
}
fn ext(p:&Path)->String{p.extension().unwrap_or_default().to_string_lossy().to_ascii_lowercase()}
fn regular(p:&Path)->bool{fs::symlink_metadata(p).is_ok_and(|m|m.is_file()&&m.len()<=2_000_000)}
fn resolve(base:&Path,i:usize)->R<Vec<PathBuf>>{
 let pref=load(pref(base,i));
 if pref["paused"]==true{return Err("Синхронизация выключена".into())}
 if let Some(s)=pref["file"].as_str(){
  let f=PathBuf::from(s);if !regular(&f){return Err("Выбранный конфиг недоступен".into())} return Ok(vec![f])
 }
 let root=base.join(i.to_string());
 let dir=paths::installed(&root,&load(root.join("active.json"))).map_err(|_|"Для внешней копии выберите конфиг")?;
 let local=|f:&Path|regular(f)&&f.canonicalize().ok().is_some_and(|p|dir.canonicalize().is_ok_and(|d|p.starts_with(d)));
 let mut found=vec![];
 if i==0 {
  let cfg=load(dir.join("launcher-config.json"));
  if let Some(folder)=cfg["paths"]["dataDir"].as_str(){
   let file=Path::new(folder).join("7952987A/settings.ini");
   if local(&file){found.push(file)}
  }
  if regular(&dir.join("launcher-config.json"))&&cfg["launch"]["resolution"].is_string(){found.push(dir.join("launcher-config.json"))}
  if !found.is_empty()&&ext(&found[0])=="ini"{return Ok(found)}
 }

 if i==7{
  let folders=paths::folders(base);
  for key in ["ini","config"]{
   if let Some(f)=folders[key].as_str().map(PathBuf::from).filter(|x|regular(x)){
    if key=="config"&&f.starts_with("F:/UserData/larp-launcher"){continue}
    found.push(f)
   }
  }
  if !found.is_empty(){return Ok(found)}
 }
 let mut options=vec![];
 if i==SUSPECT && !cfg!(test) {
  if let Some(home)=std::env::var_os("LOCALAPPDATA"){
   let f=PathBuf::from(home).join("Suspect/data/suspect.toml");if regular(&f){options.push(f)}
  }
 }
 for name in ["data/suspect.toml","suspect.toml","lmb.toml","data/lmb.toml","data/7952987A/settings.ini","7952987A/settings.ini","settings.ini","data/settings.ini","config/settings.ini","config.ini","settings.toml","config.toml","percyport.toml","graphics.json","settings.json","config.json"]{
  let file=dir.join(name);
  if local(&file){options.push(file)}
 }
 if options.len()==1&&!found.is_empty(){options.append(&mut found)}
 else if options.len()>1{return Err("Несколько конфигов · выберите активный".into())}
 if options.is_empty()&&!found.is_empty(){return Ok(found)}
 if options.is_empty(){return Err("Откройте сборку один раз или выберите конфиг".into())}
 Ok(options)
}
fn ini(text:&str,p:&V,full:bool,seen:&mut BTreeSet<String>)->String{
 let mut out=String::new();
 for line in text.split_inclusive('\n'){
  let mut modified=false;
  if !line.trim_start().starts_with([';','#','[']){
   if let Some((head,tail))=line.split_once('='){
    let k=head.trim();
    if let Some(v)=p[k].as_str().filter(|_|!full||k!="resolution"){
     let t=tail.split([';','#']).next().unwrap();let start=t.len()-t.trim_start_matches([' ','\t']).len();
     let end=t.trim_end().len().max(start);
     out.push_str(head);out.push('=');out.push_str(&tail[..start]);out.push_str(v);out.push_str(&tail[end..]);
     seen.insert(k.into());modified=true;
    }
   }
  }
  if !modified{out.push_str(line)}
 }
 if full{
  let nl=if text.contains("\r\n"){"\r\n"}else{"\n"};
  for(k,v)in p.as_object().unwrap(){
   if k!="resolution"&&seen.insert(k.clone()){
    if !out.is_empty()&&!out.ends_with('\n'){out.push_str(nl)}
    out.push_str(&format!("{k} = {}{nl}",v.as_str().unwrap()))
   }
  }
 }
 out
}
fn atom(old:&V,v:&str)->Option<V>{
 if old.is_boolean(){return match v{"on"|"true"=>Some(json!(true)),"off"|"false"=>Some(json!(false)),_=>None}}
 if old.is_number(){return v.parse::<serde_json::Number>().ok().map(V::Number)}
 old.is_string().then(||json!(v))
}
fn json_patch(o:&mut V,p:&V,seen:&mut BTreeSet<String>){
 if let Some(map)=o.as_object_mut(){for (key,v) in map{
  if let Some(n)=p[key].as_str().and_then(|s|atom(v,s)){*v=n;seen.insert(key.clone());}
 }}
}
fn edit(f:&Path,text:&str,p:&V,full:bool,seen:&mut BTreeSet<String>)->R<String>{
 let name=f.file_name().unwrap_or_default().to_string_lossy().to_ascii_lowercase();
 match ext(f).as_str(){
 "ini"=>Ok(ini(text,p,full,seen)),
 "json"=>{
  let mut o:V=serde_json::from_str(text)?;
  let old=o.clone();
  if name=="launcher-config.json" {
   if o["launch"]["resolution"].is_string()&&p["resolution"].is_string(){o["launch"]["resolution"]=p["resolution"].clone();seen.insert("resolution".into());}
  }else{
   json_patch(&mut o,p,seen);
   for key in ["graphics","display","settings","video","controls","rendering"]{if let Some(m)=o.get_mut(key){json_patch(m,p,seen)}}
  }
  if old==o{return Ok(text.into())}Ok(serde_json::to_string_pretty(&o)?)
 }
 "toml"=>{
  use toml_edit::{DocumentMut,Item,Value as T};
  let mut doc=text.parse::<DocumentMut>().map_err(|_|"Неподдерживаемый TOML")?;
  let mapped=matches!(name.as_str(),"suspect.toml"|"lmb.toml");
  let spec:V=serde_json::from_str(include_str!("../mapping.json"))?;
  for (key,value) in p.as_object().unwrap(){
   let v=value.as_str().unwrap();
   if mapped{
    let rule=&spec[key];let Some(s)=rule[2][v].as_str()else{continue};
    let section=rule[0].as_str().unwrap();
    let Some(tab)=doc.get_mut(section).and_then(Item::as_table_mut)else{continue};
    let mut x=match rule[1].as_str(){Some("int")=>T::from(s.parse::<i64>()?),Some("float")=>T::from(s.parse::<f64>()?),Some("bool")=>T::from(s=="on"),_=>T::from(s)};
    if let Some(prev)=tab.get(key){let Some(old)=prev.as_value()else{continue};*x.decor_mut()=old.decor().clone()}
    tab.insert(key,Item::Value(x));seen.insert(key.clone());
   }else{
    for section in ["","graphics","display","settings","video","controls","rendering"]{
     let tab=if section.is_empty(){Some(doc.as_table_mut())}else{doc.get_mut(section).and_then(Item::as_table_mut)};
     let Some(old)=tab.and_then(|t|t.get_mut(key)).and_then(Item::as_value_mut)else{continue};
     let mut new=match old{T::Boolean(_) if matches!(v,"on"|"off")=>T::from(v=="on"),T::String(_)=>T::from(v),T::Integer(_) if v.parse::<i64>().is_ok()=>T::from(v.parse::<i64>()?),T::Float(_) if v.parse::<f64>().is_ok()=>T::from(v.parse::<f64>()?),_=>continue};
     *new.decor_mut()=old.decor().clone();*old=new;seen.insert(key.clone());
    }
   }
  }
  Ok(doc.to_string())
 }
 _=>Err("Формат не поддерживается".into())
 }
}
fn patch(f:&Path,p:&V,full:bool)->R<BTreeSet<String>>{
 if !regular(f){return Err("Конфиг недоступен или превышает 2 МБ".into())}
 let old=fs::read_to_string(f).map_err(|_|"Конфиг должен быть в UTF-8")?;
 let plain=old.trim_start_matches('\u{feff}');
 let mut seen=BTreeSet::new();
 let out=edit(f,plain,p,full,&mut seen)?;
 if !seen.is_empty()&&out!=plain{
  let next=format!("{}{}",&old[..old.len()-plain.len()],out);
  let parent=f.parent().ok_or("Нет каталога")?;
  let name=f.file_name().and_then(|v|v.to_str()).ok_or("Неверное имя")?;
  if fs::read_to_string(f)?!=old{return Err("Файл изменился. Закройте сборку".into())}
  store(parent,&format!("{name}.graphite.bak"),old.as_bytes())?;
  if fs::read_to_string(f)?!=old{return Err("Файл изменился. Повторите позже".into())}
  store(parent,name,next.as_bytes())?;
 }
 Ok(seen)
}
pub fn sync(base:&Path,i:usize)->V{
 let perform=||->R<V>{
  let _lock=WRITER.lock().map_err(|_|"Повторите позже")?;
  let mut p=load(paths::profile(base).join("profile.json"));
  let neural=p["neural_rendering"]=="on";
  let schema:V=serde_json::from_str(include_str!("../options.json"))?;
  let obj=p.as_object_mut().ok_or("Сначала сохраните профиль")?;
  obj.retain(|k,v|(neural||!k.starts_with("neural_rendering_"))&&v.is_string()&&schema[k].as_array().is_some_and(|a|a.contains(v)));
  if obj.is_empty(){return Err("Нет параметров для переноса".into())}
  let files=resolve(base,i)?;
  let mut seen=BTreeSet::new();
  for f in &files{seen.extend(patch(f,&p,i==7&&f.file_name().is_some_and(|n|n.eq_ignore_ascii_case("settings.ini")))?)}
  let skipped=p.as_object().unwrap().keys().filter(|k|!seen.contains(*k)).collect::<Vec<_>>();
  Ok(json!({"count":seen.len(),"total":p.as_object().unwrap().len(),"files":files,"skipped":skipped}))
 };
 perform().unwrap_or_else(|e|json!({"reason":e.to_string()}))
}

#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn ini_merges_and_preserves(){
  let mut seen=BTreeSet::new();
  let src="; keep\r\n[picture]\r\n  hdr = off  # help\r\nunknown = 9\r\n";
  let data=json!({"hdr":"on","gamma":"10","resolution":"1920x1080"});
  let changed=ini(src,&data,true,&mut seen);
  assert_eq!(changed,src.replace("off","on")+"gamma = 10\r\n");
  assert_eq!(seen.len(),2);
  assert_eq!(ini(src,&data,false,&mut BTreeSet::new()),src.replace("off","on"));
 }
 #[test]fn two_toml_dialects(){
  for file in ["suspect.toml","lmb.toml"]{
   let mut seen=BTreeSet::new();
   let out=edit(Path::new(file),"[graphics]\nupscaler_mode = \"native\" # keep\nother = 7\n[display]\n", &json!({"upscaler_mode":"performance","frame_rate":"60","hdr":"off","bad":"x"}),false,&mut seen).unwrap();
   assert!(out.contains("\"perf\" # keep")&&out.contains("frame_rate = 60")&&out.contains("hdr = false")&&out.contains("other = 7"));
   assert_eq!(seen.len(),3);
  }
 }
 #[test]fn typed_json_merges(){
  let mut seen=BTreeSet::new();
  let out=edit(Path::new("config.json"),r#"{"graphics":{"frame_rate":90,"hdr":false,"other":7}}"#,&json!({"frame_rate":"60","hdr":"on","bad":"x"}),false,&mut seen).unwrap();
  assert_eq!(serde_json::from_str::<V>(&out).unwrap(),json!({"graphics":{"frame_rate":60,"hdr":true,"other":7}}));
 }
 #[test]fn all_slots_and_backup(){
  let dir=std::env::temp_dir().join(format!("Graphite-test-sync-{}",rand::random::<u64>()));
  fs::create_dir_all(&dir).unwrap();
  save(&dir,&json!({"hdr":"on","resolution":"1920x1080"})).unwrap();
  for i in [0,1,2,3,4,5,6,7,8,SUSPECT]{
   let h="a".repeat(64);let root=dir.join(i.to_string());let dst=root.join(&h);
   fs::create_dir_all(&dst).unwrap();
   store(&root,"active.json",&serde_json::to_vec(&json!({"hash":h})).unwrap()).unwrap();
   fs::write(dst.join("settings.ini"),"\u{feff}hdr = off\n").unwrap();
   if i==7{select(&dir,i,Some(&dst.join("settings.ini"))).unwrap()}
   assert_eq!(sync(&dir,i)["count"],1);
   assert_eq!(fs::read_to_string(dst.join("settings.ini")).unwrap(),"\u{feff}hdr = on\n");
   assert_eq!(sync(&dir,i)["count"],1);
   assert_eq!(fs::read_to_string(dst.join("settings.ini.graphite.bak")).unwrap(),"\u{feff}hdr = off\n");
   select(&dir,i,None).unwrap();assert!(sync(&dir,i)["reason"].is_string());
  }
  fs::remove_dir_all(&dir).unwrap();
 }
}
