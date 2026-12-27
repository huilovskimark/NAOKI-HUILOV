use super::*;
pub const LIMIT:usize=40;
fn component(s:&str)->bool{
 !s.is_empty() && s.len()<=200 && !s.contains("..") && s!="." &&
 s.bytes().all(|c|c.is_ascii_alphanumeric()||b"-._+".contains(&c))
}
fn link(input:&str)->R<(String,String,String)>{
 let p:Vec<_>=input.trim().trim_end_matches('/').strip_prefix("https://github.com/").ok_or("Нужна HTTPS-ссылка на GitHub Releases")?.split('/').collect();
 if !p.iter().all(|s|component(s)){return Err("Недопустимые символы в ссылке".into())}
 let (tag,file)=match &p[..] {
  [_,_]|[_,_,"releases"]|[_,_,"releases","latest"]=>("latest".to_string(),""),
  [_,_,"releases","tag",t]=>(format!("tags/{t}"),""),
  [_,_,"releases","download",t,f] if f.to_ascii_lowercase().ends_with(".zip")=>(format!("tags/{t}"),*f),
  _=>return Err("Вставьте ссылку на проект, релиз или ZIP из GitHub Releases".into())
 };
 Ok((format!("{}/{}",p[0],p[1]),tag,file.into()))
}
pub fn choices(input:&str)->R<V>{
 let (repo,tag,file)=link(input)?;
 let response=request_repo(8,format!("https://api.github.com/repos/{repo}/releases/{tag}"),&repo)?;
 let data:V=serde_json::from_reader(response.into_reader().take(4_000_000))?;
 choices_for(&repo,&file,&data)
}
fn choices_for(repo:&str,file:&str,data:&V)->R<V>{
 let tag=data["tag_name"].as_str().filter(|s|component(s)).ok_or("Неизвестный тег")?;
 let mut choices=vec![];
 for asset in data["assets"].as_array().ok_or("Нет файлов релиза")? {
  let name=asset["name"].as_str().unwrap_or("");
  let lower=name.to_ascii_lowercase();
  if (!file.is_empty()&&name!=file)||!component(name)||!lower.ends_with(".zip")||lower.contains("source")||lower.contains("linux")||lower.contains("macos"){continue}
  let url=format!("https://github.com/{repo}/releases/download/{tag}/{name}");
  let size=asset["size"].as_u64().unwrap_or(0);
  let Some(hash)=asset["digest"].as_str().and_then(|s|s.strip_prefix("sha256:")).filter(|s|valid(s)) else {continue};
  if asset["browser_download_url"]!=url||!(1..=400000000).contains(&size){continue}
  choices.push(json!({"repo":repo,"tag":tag,"name":name,"url":url,"hash":hash,"mb":size/1000000,"size":size}));
 }
 if choices.is_empty(){return Err("Нет подходящего ZIP до 400 МБ с SHA-256 от GitHub. Проверьте адрес и регистр имени проекта".into())}
 Ok(json!(choices))
}
pub fn catalogue(base:&Path)->R<Vec<V>> {
 let path=base.join("sources.json");
 let mut list:Vec<V>=if path.exists(){serde_json::from_slice(&fs::read(path)?)?}else{vec![]};
 list.resize(LIMIT-8,V::Null);
 Ok(list)
}
pub fn persist(base:&Path,list:&[V])->R<()>{store(base,"sources.json",&serde_json::to_vec(list)?)}
pub fn validate(a:&V)->R<String>{
 let (repo,_,file)=link(a["url"].as_str().ok_or("Нет ссылки")?)?;
 if file.is_empty()||a["repo"]!=repo||a["name"]!=file{return Err("Некорректный пакет".into())}
 Ok(repo)
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn restricted_links(){
 for s in ["http://github.com/a/b","https://github.com.evil/a/b","https://github.com/a/../b","https://github.com/a/b/releases/download/x/b.exe","https://github.com/a/b?x"]{assert!(link(s).is_err())}
 let u="https://github.com/a/b/releases/download/v2/windows.zip";
 assert_eq!(link(u).unwrap(),("a/b".into(),"tags/v2".into(),"windows.zip".into()));
 let mut d=json!({"tag_name":"v2","assets":[{"name":"windows.zip","browser_download_url":u,"size":1,"digest":format!("sha256:{}","1".repeat(64))}]});
 assert_eq!(choices_for("a/b","",&d).unwrap()[0]["name"],"windows.zip");
 assert!(choices_for("a/c","",&d).is_err());
 d["assets"][0]["digest"]=V::Null;assert!(choices_for("a/b","",&d).is_err());
 }
}
