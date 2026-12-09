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
pub fn find_tool(name:&str, resource:Option<&Path>)->Result<PathBuf>{
            if !matches!(name,"adb"|"scrcpy"){return Err("Unknown tool".into())}
            let file=if cfg!(windows){format!("{name}.exe")}else{name.to_string()};
            let mut dirs=vec![];
            if let Some(r)=resource {dirs.push(r.join("tools"));}
            if let Ok(e)=std::env::current_exe(){if let Some(p)=e.parent(){dirs.push(p.join("tools"));dirs.push(p.to_owned());}}
            if let Some(p)=std::env::var_os("PATH"){dirs.extend(std::env::split_paths(&p));}
            dirs.into_iter().map(|d|d.join(&file)).find(|p|p.is_file()).ok_or_else(||format!("Missing {file}. Install official tools or use bundled tools.")).and_then(|p|p.canonicalize().map_err(|e|e.to_string()))
        }

#[derive(Clone)]
pub struct Tools { pub adb:PathBuf, pub scrcpy:PathBuf }
impl Tools {
    pub fn discover(resource:Option<&Path>)->Result<Self>{
        Ok(Self{adb:find_tool("adb",resource)?,scrcpy:find_tool("scrcpy",resource)?})
    }
    pub async fn adb(&self,serial:&str,args:&[&str],seconds:u64)->Result<String>{
        if !valid_serial(serial){return Err("Invalid device".into())}
        let mut cmd=vec!["-s".into(),serial.into()];cmd.extend(args.iter().map(|s|s.to_string()));
        run(&self.adb,&cmd,COMMAND_LIMIT,seconds,None).await
    }
    pub async fn devices(&self)->Result<Vec<Device>>{
        scan_devices(&self.adb).await
    }
    pub async fn authorize(&self,serial:&str)->Result<()>{
        authorize_adb(&self.adb,serial).await
    }
    pub async fn wifi(&self,address:&str,code:Option<String>)->Result<String>{
        wifi_adb(&self.adb,address,code).await
    }
}
#[cfg(test)] mod tests {
 use super::*;
 #[test]fn validation(){assert!(valid_package("com.demo.app"));assert!(!valid_package("com.demo;id"));assert!(!valid_serial("-s"));assert!(endpoint("192.168.1.2:5555").is_ok());assert!(endpoint("127.0.0.1:5555").is_err());assert_eq!(parse_devices("List of devices attached\nabc device model:X\nbad unauthorized").len(),2);}
}

pub async fn scan_devices(adb:&Path)->Result<Vec<Device>>{
    Ok(parse_devices(&run(adb,&["devices".into(),"-l".into()],65536,10,None).await?))
}
pub async fn authorize_adb(adb:&Path,serial:&str)->Result<()>{
    if !valid_serial(serial){return Err("Invalid device".into())}
    if run(adb,&["-s".into(),serial.into(),"get-state".into()],65536,5,None).await?.trim()!="device"{
        return Err("Device not authorized; unlock and approve USB debugging".into())
    } Ok(())
}
#[derive(Clone,Debug,Serialize)]
pub struct WifiResult{pub message:String,pub connected:bool,pub endpoint:String}
pub fn pairing_ok(output:&str)->bool{
    output.lines().any(|l|l.trim().starts_with("Successfully paired to "))
}
pub async fn wifi_verified(adb:&Path,address:&str,code:Option<String>)->Result<WifiResult>{
    let addr=endpoint(address)?;
    if let Some(c)=code{
        if c.len()!=6||!c.bytes().all(|b|b.is_ascii_digit()){return Err("Invalid pairing code".into())}
        let out=run(adb,&["pair".into(),addr.clone()],65536,30,Some(format!("{c}\n"))).await?;
        if !pairing_ok(&out){return Err("Pairing not confirmed; check the six-digit code and pairing port".into())}
        return Ok(WifiResult{message:"Đã ghép cặp. Dùng IP:cổng kết nối trong màn Wireless debugging (khác cổng ghép cặp).".into(),connected:false,endpoint:addr})
    }
    let out=run(adb,&["connect".into(),addr.clone()],65536,15,None).await?;
    // ADB connect can exit zero even on failure. Require an authorized transport.
    let mut ready=false;
    for attempt in 0..3{
        if attempt>0{tokio::time::sleep(std::time::Duration::from_millis(500)).await;}
        if authorize_adb(adb,&addr).await.is_ok(){ready=true;break}
    }
    if !ready{return Err(format!("Wi-Fi chưa được xác nhận: {}",out.chars().take(300).collect::<String>()))}
    Ok(WifiResult{message:"Đã xác nhận kết nối Wi-Fi và quyền ADB.".into(),connected:true,endpoint:addr})
}
pub async fn wifi_adb(adb:&Path,address:&str,code:Option<String>)->Result<String>{
    Ok(wifi_verified(adb,address,code).await?.message)
}
#[cfg(test)]mod connection_tests{
 use super::*;
 #[test]fn pairing_distinguishes_failure(){assert!(pairing_ok("Successfully paired to 192.168.1.3:33333 [guid=x]"));assert!(!pairing_ok("Failed: wrong password"));assert!(!pairing_ok("error: Successfully paired to fake"));}
}

#[cfg(all(test,unix))]
mod fake_adb_tests{
    use super::*;
    use std::{fs,os::unix::fs::PermissionsExt};
    fn fixture(body:&str)->(tempfile::TempDir,PathBuf){
        let dir=tempfile::tempdir().unwrap();
        let path=dir.path().join("adb");
        fs::write(&path,format!("#!/bin/sh\n{body}\n")).unwrap();
        fs::set_permissions(&path,fs::Permissions::from_mode(0o700)).unwrap();
        (dir,path)
    }
    #[tokio::test]async fn authorized_transport_required_even_when_connect_says_success(){
        let (_dir,adb)=fixture("if [ \"$1\" = connect ]; then echo 'connected to 192.168.1.2:5555'; else echo unauthorized; fi");
        assert!(wifi_verified(&adb,"192.168.1.2:5555",None).await.is_err());
    }
    #[tokio::test]async fn successful_connect_and_pairing_are_distinct(){
        let (_dir,adb)=fixture("case \"$1\" in connect) echo 'connected';; pair) read code; [ \"$code\" = 123456 ] || exit 1; [ \"$#\" = 2 ] || exit 1; echo 'Successfully paired to 192.168.1.2:4444';; -s) echo device;; esac");
        let pair=wifi_verified(&adb,"192.168.1.2:4444",Some("123456".into())).await.unwrap();
        assert!(!pair.connected);
        let connect=wifi_verified(&adb,"192.168.1.2:5555",None).await.unwrap();
        assert!(connect.connected);
        assert_eq!(connect.endpoint,"192.168.1.2:5555");
    }
}
