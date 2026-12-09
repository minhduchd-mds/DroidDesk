#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use droiddesk_core::{catalog::{self,App},device::{self,Device,Tools,DESKTOP},recovery::Recovery,finder,process::Result,session::{Profile,Sessions,SessionView}};
use std::{collections::{HashMap,HashSet,VecDeque},time::{Duration,Instant}};
use tauri::{Manager,State,AppHandle};
use tokio::sync::Mutex;

#[derive(Default)]
struct Engine { sessions:Sessions, catalogs:HashMap<String,Vec<App>>, recovery:Recovery, messages:VecDeque<String> }
impl Engine{fn note(&mut self,s:String){if self.messages.len()>=64{self.messages.pop_front();}self.messages.push_back(s.chars().take(600).collect());}}
type Shared=Mutex<Engine>;
fn tools(app:&AppHandle)->Result<Tools>{Tools::discover(app.path().resource_dir().ok().as_deref())}
fn adb(app:&AppHandle)->Result<std::path::PathBuf>{device::find_tool("adb",app.path().resource_dir().ok().as_deref())}
// Only passed to ADB-only catalog, Finder and diagnostic functions.
fn adb_tools(app:&AppHandle)->Result<Tools>{Ok(Tools{adb:adb(app)?,scrcpy:std::path::PathBuf::new()})}

#[derive(serde::Serialize)]
struct Snapshot{devices:Vec<Device>,sessions:Vec<SessionView>,messages:Vec<String>,catalog_ready:Vec<String>,stream_available:bool,reconnect_target:Option<String>}
#[tauri::command]
async fn snapshot(app:AppHandle,state:State<'_,Shared>,serial:Option<String>)->Result<Snapshot>{
    let _=serial;
    let adb=adb(&app)?;
    let mut e=state.lock().await;
    let devices=device::scan_devices(&adb).await?;
    let ready:HashSet<String>=devices.iter().filter(|d|d.state=="device").map(|d|d.serial.clone()).collect();
    let mut messages=e.sessions.reap().await;
    e.sessions.disconnect_missing(&ready).await;
    e.catalogs.retain(|s,_|ready.contains(s));
    messages.extend(e.messages.drain(..));
    let stream_available=tools(&app).is_ok();
    Ok(Snapshot{devices,sessions:e.sessions.views(),messages,catalog_ready:e.catalogs.keys().cloned().collect(),stream_available,reconnect_target:e.recovery.target().map(str::to_owned)})
}
// Heartbeats run separately from the engine lock, including during catalog sync and downloads.
fn background(app:AppHandle,heartbeats:droiddesk_core::session::Heartbeats){
    let h=app.clone();
    tauri::async_runtime::spawn(async move{
        loop{
            if let Ok(adb)=adb(&h){heartbeats.tick(&adb).await;}
            tokio::time::sleep(Duration::from_secs(4)).await;
        }
    });
    tauri::async_runtime::spawn(async move{
        let mut cursor=0usize;
        loop{
            let state=app.state::<Shared>();
            if let Ok(mut e)=state.try_lock(){
                if let Ok(adb)=adb(&app){
                    if let Ok(devices)=device::scan_devices(&adb).await{
                        let ready:HashSet<_>=devices.iter().filter(|d|d.state=="device").map(|d|d.serial.clone()).collect();
                        for msg in e.sessions.reap().await{e.note(msg)}
                        e.sessions.disconnect_missing(&ready).await;
                        e.catalogs.retain(|s,_|ready.contains(s));
                        let connected=e.recovery.target().is_some_and(|s|ready.contains(s));
                        if let Some(target)=e.recovery.observe(connected,Instant::now()){
                            match device::wifi_verified(&adb,&target,None).await{
                                Ok(_)=>e.note("Wi-Fi đã kết nối lại. Mở Desktop thủ công để khôi phục phiên.".into()),
                                Err(err)=>e.note(format!("Thử kết nối lại Wi-Fi: {err}"))
                            }
                        }
                        if let Ok(t)=tools(&app){
                            let mut serials=e.sessions.bridge_serials();serials.sort();
                            if !serials.is_empty(){
                                let serial=serials[cursor%serials.len()].clone();cursor=cursor.wrapping_add(1);
                                let allowed:HashSet<_>=e.catalogs.get(&serial).into_iter().flatten().map(|a|a.package.clone()).collect();
                                match e.sessions.poll_bridge(&t,&serial,&allowed).await{Ok(messages)=>{for msg in messages{e.note(msg)}},Err(err)=>e.note(format!("Bridge: {err}"))}
                            }
                        }
                    }
                }
            }
            tokio::time::sleep(Duration::from_secs(3)).await;
        }
    });
}
#[tauri::command]
async fn sync_apps(app:AppHandle,state:State<'_,Shared>,serial:String)->Result<Vec<App>>{
    let mut e=state.lock().await;
    // Fail closed: a failed refresh must not leave a launchable stale catalog.
    e.catalogs.remove(&serial);
    let t=adb_tools(&app)?;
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
async fn wifi(app:AppHandle,state:State<'_,Shared>,address:String,code:Option<String>,auto_reconnect:Option<bool>)->Result<device::WifiResult>{
    let mut e=state.lock().await;
    if code.is_none(){e.recovery.disable();}
    let result=device::wifi_verified(&adb(&app)?,&address,code).await?;
    if result.connected{
        if auto_reconnect.unwrap_or(false){e.recovery.enable(result.endpoint.clone())}else{e.recovery.disable()}
    }
    Ok(result)
}
#[tauri::command]
async fn stop_reconnect(state:State<'_,Shared>){state.lock().await.recovery.disable();}
#[tauri::command]
async fn host_check(app:AppHandle)->Result<String>{
    let a=adb(&app)?;
    let v=droiddesk_core::process::run(&a,&["version".into()],65536,10,None).await?;
    let d=device::scan_devices(&a).await?;
    let engine=match tools(&app){
        Ok(t)=>match droiddesk_core::process::run(&t.scrcpy,&["--version".into()],65536,10,None).await{Ok(s)=>s.lines().next().unwrap_or("scrcpy").to_owned(),Err(e)=>format!("scrcpy: {e}")},
        Err(e)=>e
    };
    Ok(format!("{}\n{}\n{} thiết bị, {} đã cấp quyền.\nNếu chưa thấy máy: mở USB debugging, mở khóa và xác nhận RSA; kiểm tra cáp dữ liệu.",v.lines().next().unwrap_or("ADB"),engine,d.len(),d.iter().filter(|d|d.state=="device").count()))
}
#[tauri::command]
async fn list_files(app:AppHandle,serial:String,parts:Vec<String>)->Result<Vec<finder::Entry>>{finder::list(&adb_tools(&app)?,&serial,&parts).await}
#[tauri::command]
async fn download_file(app:AppHandle,serial:String,parts:Vec<String>)->Result<String>{
    finder::shared(&parts)?;
    let name=parts.last().ok_or("Missing filename")?.clone();
    let path=rfd::AsyncFileDialog::new().set_file_name(&name).save_file().await.ok_or("Cancelled")?;
    let n=finder::download(&adb_tools(&app)?,&serial,&parts,path.path()).await?;
    Ok(format!("Downloaded {n} bytes"))
}
#[tauri::command]
async fn diagnostics(app:AppHandle,serial:String)->Result<String>{
    let t=adb_tools(&app)?;t.authorize(&serial).await?;
    let model=t.adb(&serial,&["shell","getprop","ro.product.model"],5).await?;
    let api=t.adb(&serial,&["shell","getprop","ro.build.version.sdk"],5).await?;
    let mem=t.adb(&serial,&["shell","cat","/proc/meminfo"],5).await?;
    let lines=mem.lines().filter(|s|s.starts_with("MemTotal:")||s.starts_with("MemAvailable:")).collect::<Vec<_>>().join("\n");
    let installed=t.adb(&serial,&["shell","pm","path",DESKTOP],5).await.map(|s|s.trim().starts_with("package:")).unwrap_or(false);
    let bridge=t.adb(&serial,&["shell","run-as",DESKTOP,"id"],5).await.is_ok();
    let audio_api=api.trim().parse::<u32>().unwrap_or(0);
    let audio=if audio_api>=33{"PC / cả hai (cần thử thực tế)"}else if audio_api>=30{"PC (cần thử thực tế)"}else{"Không hỗ trợ capture audio qua scrcpy"};
    Ok(format!("{} · Android API {}\nAPK: {}\nBridge run-as: {}\nÂm thanh: {}\n{}",model.trim(),api.trim(),if installed{"Đã cài"}else{"Thiếu hoặc chưa xác minh"},if bridge{"Được phép"}else{"Chưa xác minh"},audio,lines))
}
fn main(){
    if std::env::args().any(|a|a=="--self-test"){
        let result=tauri::async_runtime::block_on(async{
            let t=Tools::discover(None)?;
            let _=droiddesk_core::process::run(&t.adb,&["version".into()],65536,15,None).await?;
            let _=droiddesk_core::process::run(&t.scrcpy,&["--version".into()],65536,15,None).await?;
            let help=droiddesk_core::process::run(&t.scrcpy,&["--help".into()],65536,15,None).await?;
            if !["--new-display","--start-app","--no-video","--no-control","--require-audio"].iter().all(|f|help.contains(*f)){return Err("Missing scrcpy features".into())}
            if !t.scrcpy.with_file_name("scrcpy-server").is_file(){return Err("Missing scrcpy-server".into())}
            Ok::<(),String>(())
        });
        if let Err(err)=result{eprintln!("{err}");std::process::exit(1)}return
    }
    let e=Engine::default();let heartbeats=e.sessions.heartbeats();
    tauri::Builder::default().manage(Mutex::new(e))
        .setup(move |app|{background(app.handle().clone(),heartbeats.clone());Ok(())})
        .invoke_handler(tauri::generate_handler![snapshot,sync_apps,launch,audio,close_session,wifi,stop_reconnect,host_check,list_files,download_file,diagnostics])
        .run(tauri::generate_context!()).expect("DroidDesk startup failed");
}
