use crate::{device::Tools,process::{command,run,Result}};
use std::{path::Path,time::Duration,process::Stdio};
use tokio::{io::{AsyncReadExt,AsyncWriteExt},time::timeout};
pub const MAX_FILE:u64=256*1024*1024;
pub const ROOTS:[&str;6]=["Download","Documents","DCIM","Pictures","Movies","Music"];
fn quote(s:&str)->String{format!("'{}'",s.replace('\'',"'\\''"))}
pub fn shared(parts:&[String])->Result<String>{
    if parts.is_empty()||parts.len()>24||!ROOTS.contains(&parts[0].as_str())||parts.iter().any(|s|s.is_empty()||s.len()>255||s=="."||s==".."||s.contains('/')||s.contains('\\')||s.chars().any(|c|c.is_control())){return Err("Invalid shared path".into())}
    Ok(format!("/storage/emulated/0/{}",parts.join("/")))
}
async fn checked(tools:&Tools,serial:&str,parts:&[String],kind:&str)->Result<String>{
    tools.authorize(serial).await?;
    let path=shared(parts)?;
    let root=tools.adb(serial,&["shell","realpath /storage/emulated/0"],10).await?;
    let root=root.trim();
    if !matches!(root,"/storage/emulated/0"|"/mnt/user/0/emulated/0"|"/mnt/runtime/default/emulated/0"){return Err("Unverified shared root".into())}
    let cmd=format!("test -{kind} {} && realpath {}",quote(&path),quote(&path));
    let canonical=tools.adb(serial,&["shell",&cmd],10).await?;
    if canonical.trim()!=format!("{root}/{}",parts.join("/")){return Err("Unverified path or symlink".into())} Ok(path)
}
#[derive(serde::Serialize)]
pub struct Entry{pub name:String,pub directory:bool}
pub async fn list(tools:&Tools,serial:&str,parts:&[String])->Result<Vec<Entry>>{
    let path=checked(tools,serial,parts,"d").await?;
    let mut out=vec![];
    for (kind,directory) in [("d",true),("f",false)]{
        let cmd=format!("find {} -mindepth 1 -maxdepth 1 -type {kind} -print0",quote(&path));
        let raw=run(&tools.adb,&["-s".into(),serial.into(),"shell".into(),"-T".into(),cmd],1024*1024,15,None).await?;
        for p in raw.split('\0').take(500){
            if let Some(name)=p.strip_prefix(&format!("{path}/")){
                let mut next=parts.to_vec();next.push(name.into());
                if shared(&next).is_ok(){out.push(Entry{name:name.into(),directory});}
            }
        }
    } Ok(out)
}
// Native callers must supply a user-selected destination. Refuse overwrite.
pub async fn download(tools:&Tools,serial:&str,parts:&[String],dest:&Path)->Result<u64>{
    let path=checked(tools,serial,parts,"f").await?;
    let raw=tools.adb(serial,&["shell",&format!("stat -c %s {}",quote(&path))],10).await?;
    let expected=raw.trim().parse::<u64>().map_err(|_|"Invalid file size")?;
    if expected>MAX_FILE{return Err("File exceeds 256 MiB".into())}
    let parent=dest.parent().ok_or("Missing destination parent")?;
    let temp=tempfile::NamedTempFile::new_in(parent).map_err(|e|e.to_string())?;
    let mut sink=tokio::fs::File::from_std(temp.reopen().map_err(|e|e.to_string())?);
    let args=vec!["-s".into(),serial.into(),"shell".into(),"-T".into(),format!("head -c {} < {}",expected+1,quote(&path))];
    let mut cmd=command(&tools.adb,&args);cmd.stdout(Stdio::piped()).stderr(Stdio::null()).stdin(Stdio::null());
    let mut child=cmd.spawn().map_err(|e|e.to_string())?;
    let mut stdout=child.stdout.take().ok_or("Missing stdout")?;
    let result=timeout(Duration::from_secs(120),async{
        let mut written=0u64;let mut buf=[0u8;65536];
        loop{let n=stdout.read(&mut buf).await.map_err(|e|e.to_string())?;if n==0{break}if n as u64>expected-written{return Err("Transfer exceeds file budget".into())}sink.write_all(&buf[..n]).await.map_err(|e|e.to_string())?;written+=n as u64;}
        if !child.wait().await.map_err(|e|e.to_string())?.success()||written!=expected{return Err("Incomplete transfer".into())}
        sink.flush().await.map_err(|e|e.to_string())?;Ok::<u64,String>(written)
    }).await;
    let written=match result{Ok(Ok(n))=>n,Ok(Err(e))=>{let _=child.kill().await;return Err(e)},Err(_)=>{let _=child.kill().await;return Err("Transfer timed out".into())}};
    drop(sink);
    temp.persist_noclobber(dest).map_err(|e|e.to_string())?;
    Ok(written)
}
#[cfg(test)]mod tests{use super::*;#[test]fn paths(){assert!(shared(&["Download".into(),"a.txt".into()]).is_ok());assert!(shared(&["Download".into(),"..".into()]).is_err());assert!(shared(&["data".into()]).is_err());}}
