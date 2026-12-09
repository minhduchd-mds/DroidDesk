use crate::{device::{Tools,DESKTOP,valid_package,valid_serial},process::{command,Result}};
use serde::{Serialize,Deserialize};
use std::{collections::{HashMap,HashSet,VecDeque},sync::{Arc,Mutex},process::Stdio};
use tokio::{process::Child,io::{AsyncRead,AsyncReadExt}};
use uuid::Uuid;

pub const MAX_SESSIONS:usize=16;
const LOG_LIMIT:usize=65536;
#[derive(Clone,Copy,Debug,Serialize,Deserialize)]
#[serde(rename_all="snake_case")]
pub enum Profile{Saver,Balanced,High,Experimental60}
impl Profile {
    pub fn limit(self)->usize{match self{Self::High=>4,Self::Experimental60=>1,_=>3}}
    pub fn config(self,desktop:bool)->(&'static str,u32,&'static str){match (self,desktop){
        (Self::Saver,true)=>("960x540/120",12,"1M"),(Self::Saver,false)=>("480x854/160",20,"1M"),
        (Self::Balanced,true)=>("1280x720/120",15,"1M"),(Self::Balanced,false)=>("540x960/180",30,"2M"),
        (Self::High,true)=>("1920x1080/160",30,"4M"),(Self::High,false)=>("720x1280/240",45,"4M"),
        (Self::Experimental60,true)=>("1280x720/120",15,"1M"),(Self::Experimental60,false)=>("720x1280/240",60,"6M")}}
}
#[derive(Clone,Debug,Serialize)]
pub struct SessionView{pub serial:String,pub package:String,pub size:String,pub fps:u32,pub kind:String}
struct Session{child:Child,view:SessionView,log:Arc<Mutex<VecDeque<u8>>>}
struct Bridge{token:String,seen:HashSet<String>,profile:Profile}
#[derive(Clone,Default)]
pub struct Heartbeats(Arc<Mutex<HashMap<String,String>>>);
impl Heartbeats {
    fn register(&self,serial:&str,token:&str){if !valid_serial(serial)||token.len()!=32||!token.bytes().all(|c|c.is_ascii_digit()||(b'a'..=b'f').contains(&c)){return}if let Ok(mut m)=self.0.lock(){if m.contains_key(serial)||m.len()<MAX_SESSIONS{m.insert(serial.into(),token.into());}}}
    fn remove(&self,serial:&str){if let Ok(mut m)=self.0.lock(){m.remove(serial);}}
    pub fn snapshot(&self)->Vec<(String,String)>{self.0.lock().map(|m|m.iter().map(|(s,t)|(s.clone(),t.clone())).collect()).unwrap_or_default()}
    pub async fn tick(&self,adb:&std::path::Path){
        let mut jobs=tokio::task::JoinSet::new();
        for (serial,token) in self.snapshot(){
            let adb=adb.to_owned();let registry=self.clone();
            jobs.spawn(async move{
                if !registry.snapshot().iter().any(|(s,t)|s==&serial&&t==&token){return}
                let script=format!("test \"$(cat files/pc-window-session)\" = {token} && touch files/pc-window-session");
                let args=vec!["-s".into(),serial,"shell".into(),format!("run-as {DESKTOP} sh -c '{script}'")];
                let _=crate::process::run(&adb,&args,16384,4,None).await;
            });
        }
        while jobs.join_next().await.is_some(){}
    }
}
#[derive(Default)]
pub struct Sessions{items:HashMap<(String,String),Session>,bridges:HashMap<String,Bridge>,heartbeats:Heartbeats}
fn drain<R:AsyncRead+Unpin+Send+'static>(mut reader:R,log:Arc<Mutex<VecDeque<u8>>>){
    tokio::spawn(async move{let mut buf=[0;8192];while let Ok(n)=reader.read(&mut buf).await{if n==0{break}if let Ok(mut tail)=log.lock(){let excess=(tail.len()+n).saturating_sub(LOG_LIMIT);tail.drain(..excess);tail.extend(&buf[..n]);}}});
}
pub fn video_args(serial:&str,pkg:&str,profile:Profile)->Result<Vec<String>>{
    if !valid_serial(serial)||!valid_package(pkg){return Err("Invalid launch target".into())}
    let (size,fps,rate)=profile.config(pkg==DESKTOP);
    Ok(vec![format!("--serial={serial}"),format!("--new-display={size}"),format!("--start-app={pkg}"),format!("--window-title=DroidDesk | {pkg}"),"--no-audio".into(),format!("--max-fps={fps}"),format!("--video-bit-rate={rate}"),"--video-codec=h264".into(),"--video-buffer=0".into(),"--print-fps".into()])
}
pub fn audio_args(serial:&str,codec:&str,duplicate:bool,api:u32)->Result<Vec<String>>{
    if !valid_serial(serial)||!matches!(codec,"aac"|"opus")||api<30||(duplicate&&api<33){return Err("Unsupported audio configuration".into())}
    let mut a=vec![format!("--serial={serial}"),"--no-video".into(),"--no-control".into(),format!("--audio-codec={codec}"),"--audio-buffer=100".into(),format!("--audio-source={}",if duplicate{"playback"}else{"output"}),"--require-audio".into()];
    if duplicate{a.push("--audio-dup".into())} Ok(a)
}

const BRIDGE_BATCH:usize=8;
const BRIDGE_SEEN_LIMIT:usize=2048;
// Select only requests this poll will handle. No mutation of seen while scanning.
fn bridge_batch(raw:&str,token:&str,seen:&HashSet<String>)->Result<Vec<(String,String)>>{
    if raw.len()>49152{return Err("Bridge queue exceeds budget".into())}
    let mut batch=Vec::new();
    let mut picked=HashSet::new();
    let remaining=BRIDGE_SEEN_LIMIT.saturating_sub(seen.len());
    for line in raw.lines(){
        let mut fields=line.split('|');
        let (Some(t),Some(id),Some(pkg))=(fields.next(),fields.next(),fields.next()) else{continue};
        if fields.next().is_some()||t!=token||Uuid::parse_str(id).is_err()||!valid_package(pkg)||pkg==DESKTOP||seen.contains(id)||!picked.insert(id){continue}
        if remaining==0{return Err("Bridge request budget exhausted; reopen Desktop".into())}
        batch.push((id.to_owned(),pkg.to_owned()));
        if batch.len()>=BRIDGE_BATCH.min(remaining){break}
    }
    Ok(batch)
}

impl Sessions {
    pub fn heartbeats(&self)->Heartbeats{self.heartbeats.clone()}
    pub fn bridge_serials(&self)->Vec<String>{self.bridges.keys().cloned().collect()}
    fn start(&mut self,tools:&Tools,view:SessionView,args:Vec<String>)->Result<()>{
        let key=(view.serial.clone(),view.package.clone());
        if self.items.contains_key(&key){return Err("Session already open".into())}
        if self.items.len()>=MAX_SESSIONS{return Err("Global session limit".into())}
        let mut cmd=command(&tools.scrcpy,&args);cmd.env("ADB",&tools.adb).stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
        if let Some(p)=tools.scrcpy.parent(){cmd.current_dir(p);}
        let mut child=cmd.spawn().map_err(|e|e.to_string())?;
        let log=Arc::new(Mutex::new(VecDeque::new()));
        if let Some(p)=child.stdout.take(){drain(p,log.clone())}
        if let Some(p)=child.stderr.take(){drain(p,log.clone())}
        self.items.insert(key,Session{child,view,log});Ok(())
    }
    pub async fn reap(&mut self)->Vec<String>{
        let mut ended=vec![];let mut errors=vec![];
        for (key,s) in &mut self.items {
            if let Ok(Some(status))=s.child.try_wait(){
                if !status.success(){let tail=s.log.lock().map(|b|String::from_utf8_lossy(&b.iter().copied().collect::<Vec<_>>()).into_owned()).unwrap_or_default();
                    errors.push(format!("{}: {}",key.1,tail.chars().rev().take(500).collect::<Vec<_>>().into_iter().rev().collect::<String>()));}
                ended.push(key.clone());
            }
        }
        for key in ended{self.items.remove(&key);if key.1==DESKTOP{self.bridges.remove(&key.0);self.heartbeats.remove(&key.0);}}
        let orphan:Vec<_>=self.items.keys().filter(|k|k.1=="audio-only"&&!self.items.values().any(|s|s.view.serial==k.0&&s.view.kind=="video")).cloned().collect();
        for (s,p) in orphan{let _=self.close(&s,&p).await;}
        errors
    }
    pub fn views(&self)->Vec<SessionView>{self.items.values().map(|s|s.view.clone()).collect()}
    pub async fn launch(&mut self,tools:&Tools,serial:&str,pkg:&str,profile:Profile)->Result<()>{
        self.reap().await;
        if self.items.len()>=MAX_SESSIONS{return Err("Global session limit".into())}
        tools.authorize(serial).await?;
        if self.items.contains_key(&(serial.into(),pkg.into())){return Err("Session already open".into())}
        if self.items.values().filter(|s|s.view.serial==serial&&s.view.kind=="video").count()>=profile.limit(){return Err("Video session limit".into())}
        let args=video_args(serial,pkg,profile)?;
        if pkg==DESKTOP {
            let token=Uuid::new_v4().simple().to_string();
            let script=format!("mkdir -p files && : > files/pc-window-requests && printf %s {token} > files/pc-window-session && printf %s {token} > files/pc-files-capability");
            tools.adb(serial,&["shell",&format!("run-as {DESKTOP} sh -c '{script}'")],10).await?;
            self.heartbeats.register(serial,&token);
            self.bridges.insert(serial.into(),Bridge{token,seen:HashSet::new(),profile});
        }
        let (size,fps,_)=profile.config(pkg==DESKTOP);
        let result=self.start(tools,SessionView{serial:serial.into(),package:pkg.into(),size:size.into(),fps,kind:"video".into()},args);
        if result.is_err()&&pkg==DESKTOP{self.bridges.remove(serial);self.heartbeats.remove(serial);}
        result
    }
    pub async fn audio(&mut self,tools:&Tools,serial:&str,mode:&str,codec:&str)->Result<()>{
        self.reap().await;
        if !matches!(mode,"pc"|"phone"|"both"){return Err("Invalid audio mode".into())}
        if mode=="phone"{return self.close(serial,"audio-only").await}
        tools.authorize(serial).await?;
        if !self.items.values().any(|s|s.view.serial==serial&&s.view.kind=="video"){return Err("Open Android Desktop first".into())}
        let api=tools.adb(serial,&["shell","getprop","ro.build.version.sdk"],5).await?.trim().parse::<u32>().map_err(|_|"Invalid Android version")?;
        let args=audio_args(serial,codec,mode=="both",api)?;
        self.close(serial,"audio-only").await?;
        self.start(tools,SessionView{serial:serial.into(),package:"audio-only".into(),size:"—".into(),fps:0,kind:"audio".into()},args)
    }
    pub async fn close(&mut self,serial:&str,pkg:&str)->Result<()>{
        if let Some(mut s)=self.items.remove(&(serial.into(),pkg.into())){
            if s.child.try_wait().map_err(|e|e.to_string())?.is_none(){s.child.kill().await.map_err(|e|e.to_string())?;}
        }
        if pkg==DESKTOP{self.bridges.remove(serial);self.heartbeats.remove(serial);}
        Ok(())
    }
    pub async fn poll_bridge(&mut self,tools:&Tools,serial:&str,allowed:&HashSet<String>)->Result<Vec<String>>{
        let Some(bridge)=self.bridges.get(serial) else{return Ok(vec![])};
        let token=bridge.token.clone();let profile=bridge.profile;
        let script=format!("test \"$(cat files/pc-window-session)\" = {token} && touch files/pc-window-session && head -c 49153 files/pc-window-requests");
        let raw=tools.adb(serial,&["shell",&format!("run-as {DESKTOP} sh -c '{script}'")],5).await?;
        if raw.len()>49152{return Err("Bridge queue exceeds budget".into())}
        let batch=bridge_batch(&raw,&token,&self.bridges.get(serial).ok_or("Desktop session ended")?.seen)?;
        let mut messages=vec![];
        for (id,pkg) in batch{
            messages.extend(self.reap().await);
            if !self.bridges.get(serial).is_some_and(|b|b.token==token){break}
            let message=if pkg=="com.droiddesk.files"{
                "Finder request: open Finder in Connect.".into()
            }else if !allowed.contains(&pkg){
                format!("{pkg}: app not in verified catalog; sync apps and try again.")
            }else{
                match self.launch(tools,serial,&pkg,profile).await{
                    Ok(())=>format!("{pkg}: video process started."),
                    Err(e)=>format!("{pkg}: {e}")
                }
            };
            // A request is consumed only after its outcome is reported; later requests
            // are left untouched and can be handled in the next poll.
            messages.push(message);
            if let Some(b)=self.bridges.get_mut(serial).filter(|b|b.token==token){
                b.seen.insert(id);
            }else{break}
        }
        Ok(messages)
    }
    pub async fn disconnect_missing(&mut self,ready:&HashSet<String>){
        let keys:Vec<_>=self.items.keys().filter(|k|!ready.contains(&k.0)).cloned().collect();
        for (s,p) in keys{let _=self.close(&s,&p).await;}
    }
}
#[cfg(test)]mod tests{
use super::*;
#[test]fn args(){let a=video_args("A","com.demo.app",Profile::Balanced).unwrap();assert!(a.contains(&"--no-audio".into()));assert!(!a.iter().any(|s|s=="--flex-display"));assert!(video_args("A","bad;cmd",Profile::Balanced).is_err());assert!(audio_args("A","aac",true,32).is_err());assert!(audio_args("A","aac",false,30).unwrap().contains(&"--require-audio".into()));}
}

#[cfg(test)]
mod bridge_regressions{
    use super::*;
    fn id(n:u128)->String{Uuid::from_u128(n).to_string()}
    fn requests(n:u128)->String{(1..=n).map(|i|format!("token|{}|com.demo.app{i}\n",id(i))).collect::<Vec<_>>().join("")}
    #[test]fn more_than_eight_are_not_lost(){
        let raw=requests(19);let mut seen=HashSet::new();let mut handled=vec![];
        for expected in [8,8,3,0]{
            let batch=bridge_batch(&raw,"token",&seen).unwrap();
            assert_eq!(batch.len(),expected);
            for (id,pkg) in batch{assert!(seen.insert(id));handled.push(pkg);}
        }
        assert_eq!(handled,(1..=19).map(|i|format!("com.demo.app{i}")).collect::<Vec<_>>());
    }
    #[test]fn duplicate_invalid_and_foreign_requests_do_not_consume_budget(){
        let raw=format!("wrong|{}|com.demo.app\nbad\n token|{}|com.demo.app\n{}{}",id(99),id(98),requests(1),requests(10));
        let seen=HashSet::new();
        let batch=bridge_batch(&raw,"token",&seen).unwrap();
        assert_eq!(batch.len(),8);assert_eq!(batch[0].0,id(1));assert_eq!(batch[7].0,id(8));assert!(seen.is_empty());
    }
    #[test]fn remaining_seen_capacity_is_respected(){
        let mut seen=(10000..10000+BRIDGE_SEEN_LIMIT as u128-1).map(id).collect::<HashSet<_>>();
        let batch=bridge_batch(&requests(2),"token",&seen).unwrap();
        assert_eq!(batch.len(),1);seen.insert(batch[0].0.clone());
        assert!(bridge_batch(&requests(2),"token",&seen).is_err());
        assert!(bridge_batch(&requests(1),"token",&seen).unwrap().is_empty());
        assert!(bridge_batch(&"x".repeat(49153),"token",&seen).is_err());
    }
}

#[cfg(test)]mod heartbeat_tests{
 use super::*;
 #[test]fn independent_registry_tracks_all_active_devices(){
    let h=Heartbeats::default();let observer=h.clone();let token="a".repeat(32);
    h.register("A",&token);h.register("B",&token);
    assert_eq!(observer.snapshot().len(),2);
    h.remove("A");assert_eq!(observer.snapshot(),vec![("B".into(),token.clone())]);
    h.register("B","invalid;cmd");assert_eq!(observer.snapshot(),vec![("B".into(),token)]);
 }
}
