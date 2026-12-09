#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use droiddesk_core::{catalog::{self,App},device::{Device,Tools,DESKTOP},finder,process::Result,session::{Profile,Sessions,SessionView}};
use std::collections::{HashMap,HashSet};
use tauri::{Manager,State,AppHandle};
use tokio::sync::Mutex;

#[derive(Default)]
struct Engine { sessions:Sessions, catalogs:HashMap<String,Vec<App>> }
type Shared=Mutex<Engine>;
fn tools(app:&AppHandle)->Result<Tools>{Tools::discover(app.path().resource_dir().ok().as_deref())}

#[derive(serde::Serialize)]
struct Snapshot{devices:Vec<Device>,sessions:Vec<SessionView>,messages:Vec<String>,catalog_ready:Vec<String>}
#[tauri::command]
async fn snapshot(app:AppHandle,state:State<'_,Shared>,serial:Option<String>)->Result<Snapshot>{
    let t=tools(&app)?;
    // Serialize the device observation with catalog changes; never apply an older
    // device list after a newer successful sync.
    let mut e=state.lock().await;
    let devices=t.devices().await?;
    let ready:HashSet<String>=devices.iter().filter(|d|d.state=="device").map(|d|d.serial.clone()).collect();
    let mut messages=e.sessions.reap().await;
    e.sessions.disconnect_missing(&ready).await;
    e.catalogs.retain(|s,_|ready.contains(s));
    if let Some(s)=serial.filter(|s|ready.contains(s)){
        let allowed:HashSet<_>=e.catalogs.get(&s).into_iter().flatten().map(|a|a.package.clone()).collect();
        match e.sessions.poll_bridge(&t,&s,&allowed).await{Ok(mut m)=>messages.append(&mut m),Err(err)=>messages.push(err)}
    }
    Ok(Snapshot{devices,sessions:e.sessions.views(),messages,catalog_ready:e.catalogs.keys().cloned().collect()})
}
#[tauri::command]
async fn sync_apps(app:AppHandle,state:State<'_,Shared>,serial:String)->Result<Vec<App>>{
    let mut e=state.lock().await;
    // Fail closed: a failed refresh must not leave a launchable stale catalog.
    e.catalogs.remove(&serial);
    let t=tools(&app)?;
    let apps=catalog::fetch(&t,&serial).await?;
    t.authorize(&serial).await?;
    e.catalogs.insert(serial,apps.clone());Ok(apps)
}
#[tauri::command]
async fn launch(app:AppHandle,state:State<'_,Shared>,serial:String,package:String,profile:Profile,audio_mode:String,codec:String)->Result<String>{
    let t=tools(&app)?;let mut e=state.lock().await;
    if package==DESKTOP && !e.catalogs.contains_key(&serial){
        let apps=catalog::fetch(&t,&serial).await?;e.catalogs.insert(serial.clone(),apps);
    }
    if package!=DESKTOP&&!e.catalogs.get(&serial).is_some_and(|a|a.iter().any(|p|p.package==package)){return Err("Sync apps first; unverified package".into())}
    e.sessions.launch(&t,&serial,&package,profile).await?;
    if audio_mode!="phone"&&!e.sessions.views().iter().any(|s|s.serial==serial&&s.kind=="audio"){
        if let Err(err)=e.sessions.audio(&t,&serial,&audio_mode,&codec).await{return Ok(format!("Video process started; audio: {err}"))}
    }
    Ok("Video process started; check the device window".into())
}
#[tauri::command]
async fn audio(app:AppHandle,state:State<'_,Shared>,serial:String,mode:String,codec:String)->Result<()>{
    state.lock().await.sessions.audio(&tools(&app)?,&serial,&mode,&codec).await
}
#[tauri::command]
async fn close_session(state:State<'_,Shared>,serial:String,package:String)->Result<()>{
    state.lock().await.sessions.close(&serial,&package).await
}
#[tauri::command]
async fn wifi(app:AppHandle,address:String,code:Option<String>)->Result<String>{tools(&app)?.wifi(&address,code).await}
#[tauri::command]
async fn list_files(app:AppHandle,serial:String,parts:Vec<String>)->Result<Vec<finder::Entry>>{finder::list(&tools(&app)?,&serial,&parts).await}
#[tauri::command]
async fn download_file(app:AppHandle,serial:String,parts:Vec<String>)->Result<String>{
    finder::shared(&parts)?;
    let name=parts.last().ok_or("Missing filename")?.clone();
    let path=rfd::AsyncFileDialog::new().set_file_name(&name).save_file().await.ok_or("Cancelled")?;
    let n=finder::download(&tools(&app)?,&serial,&parts,path.path()).await?;
    Ok(format!("Downloaded {n} bytes"))
}
#[tauri::command]
async fn diagnostics(app:AppHandle,serial:String)->Result<String>{
    let t=tools(&app)?;t.authorize(&serial).await?;
    let model=t.adb(&serial,&["shell","getprop","ro.product.model"],5).await?;
    let api=t.adb(&serial,&["shell","getprop","ro.build.version.sdk"],5).await?;
    let mem=t.adb(&serial,&["shell","cat","/proc/meminfo"],5).await?;
    let lines=mem.lines().filter(|s|s.starts_with("MemTotal:")||s.starts_with("MemAvailable:")).collect::<Vec<_>>().join("\n");
    Ok(format!("{} · Android API {}\n{}",model.trim(),api.trim(),lines))
}
fn main(){
    tauri::Builder::default().manage(Shared::default())
        .invoke_handler(tauri::generate_handler![snapshot,sync_apps,launch,audio,close_session,wifi,list_files,download_file,diagnostics])
        .run(tauri::generate_context!()).expect("DroidDesk startup failed");
}
