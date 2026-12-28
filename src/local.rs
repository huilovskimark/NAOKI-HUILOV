//! Existing installations are references, never owned by the installer.
use super::*;
const NAMES:[&[&str];8]=[
 &["tequila-launcher.exe","tequila.exe"],
 &["xvalkyrie.exe","xvboot.exe"],
 &["percyscarlett.exe"],
 &["gta6-boottest.exe","boottest.exe"],
 &["darner-launcher.exe","darner.exe"],
 &["vodka-continued.exe","vodka-continued-launcher.exe","vodka-launcher.exe"],
 &["larpmorebetter.exe","larp-launcher.exe"],
 &["huilov-launcher.exe","vodka-launcher.exe"]
];
pub fn exe_ok(file:&Path)->bool{
 file.is_absolute()&&!file.to_string_lossy().starts_with("\\\\")&&file.extension().is_some_and(|x|x.eq_ignore_ascii_case("exe"))&&
 fs::symlink_metadata(file).is_ok_and(|m|m.is_file()&&!m.file_type().is_symlink())
}
fn directory(p:&Path)->bool{
 fs::symlink_metadata(p).is_ok_and(|m|{
  #[cfg(windows)]{
   use std::os::windows::fs::MetadataExt;
   if m.file_attributes()&0x400!=0{return false}
  }
  m.is_dir()
 })
}
fn match_file(dir:&Path,i:usize,manual:bool)->Option<PathBuf>{
 if !directory(dir){return None}
 let label=dir.file_name()?.to_string_lossy().to_lowercase();
 let names:&[&str]=if i==SUSPECT{&["Suspect-Launcher.exe","Suspect.exe","VIctorySuspect.exe"]}else{*NAMES.get(i)?};
 for name in names{
  if !manual&&*name=="vodka-launcher.exe"{
   if i==7&&!label.contains("huilov"){continue}
   if i==5&&!label.contains("continued"){continue}
  }
  if !manual&&*name=="larp-launcher.exe"&&!label.contains("better")&&!label.contains("lmb"){continue}
  let p=dir.join(name);
  if exe_ok(&p){return Some(p)}
 }
 None
}
fn children(dir:&Path)->Vec<PathBuf>{
 if !directory(dir){return vec![]}
 let Ok(entries)=fs::read_dir(dir) else{return vec![]};
 entries.take(300).flatten().filter_map(|e|e.file_type().ok()?.is_dir().then(||e.path())).collect()
}
pub fn discover(base:&Path)->V{
 let custom=custom::catalogue(base).unwrap_or_default();
 let mut roots=vec![];
 if let Ok(exe)=std::env::current_exe(){if let Some(p)=exe.parent(){roots.push(p.to_owned())}}
 if let Some(home)=std::env::var_os("USERPROFILE"){
  let home=PathBuf::from(home);
  for name in ["Desktop","Downloads","Games","Documents/Games","OneDrive/Desktop","AppData/Local/Programs"]{roots.push(home.join(name))}
 }
 if let Some(p)=std::env::var_os("LOCALAPPDATA"){
   roots.push(PathBuf::from(&p).join("Suspect"));roots.push(PathBuf::from(p).join("VIctorySuspect"));
 }
 for var in ["ProgramFiles","ProgramFiles(x86)"]{if let Some(p)=std::env::var_os(var){roots.push(PathBuf::from(p))}}
 for drive in ["C:","D:"]{for name in ["Games","GTA6","GTA VI","GTA 6"]{roots.push(PathBuf::from(format!("{drive}/{name}")))}}
 let mut all=vec![Vec::<PathBuf>::new();SUSPECT+1];
 for root in roots{
  if !root.is_absolute()||root.to_string_lossy().starts_with("\\\\"){continue}
  let mut folders=vec![root.clone()];
  for child in children(&root){
   let label=child.file_name().unwrap_or_default().to_string_lossy().to_lowercase();
   if !custom.iter().any(|a|a["repo"].as_str().and_then(|s|s.split_once('/')).is_some_and(|(_,n)|label.contains(&n.to_ascii_lowercase())))&&!["tequila","suspect","valkyrie","scarlett","boottest","darner","vodka","larp","huilov","lmb","gta6","gta vi"].iter().any(|s|label.contains(s)){continue}
   folders.push(child.clone());folders.push(child.join("bin"));
   folders.extend(children(&child).into_iter().take(12));
  }
  for dir in folders{
   for (i,list) in all.iter_mut().enumerate(){
    if (8..SUSPECT).contains(&i)&&list.len()<8 {
      if let Some((_,n))=custom.get(i-8).and_then(|a|a["repo"].as_str()).and_then(|s|s.split_once('/')){
       if n.bytes().all(|c|c.is_ascii_alphanumeric()||b"-_.".contains(&c))&&directory(&dir){
        for name in [format!("{n}-launcher.exe"),format!("{n}.exe")]{let p=dir.join(name);if exe_ok(&p)&&!list.contains(&p){list.push(p);break}}
       }
      }
    }
    if (i<8||i==SUSPECT)&&list.len()<8{if let Some(p)=match_file(&dir,i,false){if !list.contains(&p){list.push(p)}}}
   }
  }
 }
 json!(all)
}
pub fn reference(base:&Path,i:usize)->V{
 let link=load(base.join(format!("linked-{i}.json")));
 let Some(s)=link["path"].as_str() else{return V::Null};
 json!({"path":s,"exists":exe_ok(Path::new(s))})
}
pub fn bind(base:&Path,i:usize,file:&Path)->R<()>{
 if !exe_ok(file)||file.file_name().is_some_and(|v|v.eq_ignore_ascii_case("graphite.exe")||v.eq_ignore_ascii_case("game_scarlett_master.exe")){
  return Err("Выберите EXE лаунчера сборки".into())
 }
 store(base,&format!("linked-{i}.json"),&serde_json::to_vec(&json!({"path":file}))?)
}
pub fn unlink(base:&Path,i:usize)->R<()>{
 let p=base.join(format!("linked-{i}.json"));if p.exists(){fs::remove_file(p)?}Ok(())
}
#[cfg(windows)]
pub fn choose(i:usize,exe:bool)->R<Option<PathBuf>>{
 let dialog=rfd::FileDialog::new().set_title("Уже скачана сборка? Укажите папку или EXE");
 if exe{return Ok(dialog.add_filter("Windows",&["exe"]).pick_file())}
 let Some(dir)=dialog.pick_folder()else{return Ok(None)};
 if let Some(p)=match_file(&dir,i,true){return Ok(Some(p))}
 let mut files:Vec<_>=children(&dir).iter().filter_map(|p|match_file(p,i,true)).collect();
 if files.len()==1{return Ok(files.pop())}
 Ok(rfd::FileDialog::new().set_title("Выберите EXE лаунчера сборки").set_directory(dir).add_filter("Windows",&["exe"]).pick_file())
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn tequila_preference_and_safe_unlink(){
  let d=std::env::temp_dir().join(format!("graphite-test-{}",rand::random::<u64>()));fs::create_dir(&d).unwrap();
  let exe=d.join("tequila-launcher.exe");fs::write(&exe,b"fixture").unwrap();fs::write(d.join("tequila.exe"),b"fixture").unwrap();
  assert_eq!(match_file(&d,0,false),Some(exe.clone()));
  assert!(match_file(&d,7,false).is_none());
  bind(&d,0,&exe).unwrap();
  assert_eq!(reference(&d,0)["exists"],true);
  unlink(&d,0).unwrap();
  assert!(reference(&d,0).is_null()&&exe.exists());
  fs::remove_dir_all(d).unwrap()
 }
}
