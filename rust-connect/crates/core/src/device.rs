use crate::process::{run,Result,COMMAND_LIMIT};
use serde::{Serialize,Deserialize};
use std::{path::{Path,PathBuf},net::SocketAddr};

pub const DESKTOP: &str = "com.droiddesk.workspace";
#[derive(Clone,Serialize,Deserialize,Debug)]
pub struct Device { pub serial:String, pub state:String }
pub fn valid_serial(s:&str)->bool { !s.is_empty() && s.len()<=200 && !s.starts_with('-') && s.bytes().all(|c| c.is_ascii_alphanumeric() || b"._:-[]%".contains(&c)) }
pub fn valid_package(s:&str)->bool {
    s.len()<=255 && s.contains('.') && s.split('.').all(|p| {
        let mut b=p.bytes();
        b.next().is_some_and(|c| c.is_ascii_alphabetic() || c==b'_') && b.all(|c| c.is_ascii_alphanumeric() || c==b'_')
    })
}
pub fn parse_devices(s:&str)->Vec<Device> {
    s.lines().filter_map(|l| {
        let mut words=l.split_whitespace(); let serial=words.next()?; let state=words.next()?;
        (valid_serial(serial) && matches!(state,"device"|"offline"|"unauthorized"|"recovery"|"sideload"|"bootloader"))
            .then(||Device{serial:serial.into(),state:state.into()})
    }).take(64).collect()
}
pub fn endpoint(s:&str)->Result<String>{
    let a:SocketAddr=s.trim().parse().map_err(|_|"Use IP:port or [IPv6]:port")?;
    if a.port()==0 || a.ip().is_loopback() || a.ip().is_unspecified() || a.ip().is_multicast(){return Err("Invalid device endpoint".into())}
    Ok(a.to_string())
}
#[derive(Clone)]
pub struct Tools { pub adb:PathBuf, pub scrcpy:PathBuf }
impl Tools {
    pub fn discover(resource:Option<&Path>)->Result<Self>{
        fn find(name:&str, resource:Option<&Path>)->Result<PathBuf>{
            let file=if cfg!(windows){format!("{name}.exe")}else{name.to_string()};
            let mut dirs=vec![];
            if let Some(r)=resource {dirs.push(r.join("tools"));}
            if let Ok(e)=std::env::current_exe(){if let Some(p)=e.parent(){dirs.push(p.join("tools"));dirs.push(p.to_owned());}}
            if let Some(p)=std::env::var_os("PATH"){dirs.extend(std::env::split_paths(&p));}
            dirs.into_iter().map(|d|d.join(&file)).find(|p|p.is_file()).ok_or_else(||format!("Missing {file}. Install official tools or use bundled tools.")).and_then(|p|p.canonicalize().map_err(|e|e.to_string()))
        }
        Ok(Self{adb:find("adb",resource)?,scrcpy:find("scrcpy",resource)?})
    }
    pub async fn adb(&self,serial:&str,args:&[&str],seconds:u64)->Result<String>{
        if !valid_serial(serial){return Err("Invalid device".into())}
        let mut cmd=vec!["-s".into(),serial.into()];cmd.extend(args.iter().map(|s|s.to_string()));
        run(&self.adb,&cmd,COMMAND_LIMIT,seconds,None).await
    }
    pub async fn devices(&self)->Result<Vec<Device>>{
        Ok(parse_devices(&run(&self.adb,&["devices".into(),"-l".into()],65536,10,None).await?))
    }
    pub async fn authorize(&self,serial:&str)->Result<()>{
        if self.adb(serial,&["get-state"],5).await?.trim()!="device"{return Err("Device not authorized".into())} Ok(())
    }
    pub async fn wifi(&self,address:&str,code:Option<String>)->Result<String>{
        let addr=endpoint(address)?;
        match code {
            Some(c) if c.len()==6 && c.bytes().all(|b|b.is_ascii_digit())=>run(&self.adb,&["pair".into(),addr],65536,30,Some(format!("{c}\n"))).await,
            Some(_)=>Err("Invalid pairing code".into()),
            None=>run(&self.adb,&["connect".into(),addr],65536,15,None).await
        }
    }
}
#[cfg(test)] mod tests {
 use super::*;
 #[test]fn validation(){assert!(valid_package("com.demo.app"));assert!(!valid_package("com.demo;id"));assert!(!valid_serial("-s"));assert!(endpoint("192.168.1.2:5555").is_ok());assert!(endpoint("127.0.0.1:5555").is_err());assert_eq!(parse_devices("List of devices attached\nabc device model:X\nbad unauthorized").len(),2);}
}
