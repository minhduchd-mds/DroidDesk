use crate::{device::{Tools,valid_package},process::{Result,COMMAND_LIMIT}};
use serde::{Serialize,Deserialize};
use base64::{Engine,engine::general_purpose::STANDARD};
use std::collections::BTreeMap;
#[derive(Clone,Serialize,Deserialize,Debug)]
pub struct App {pub package:String,pub label:String,pub icon:String}
pub fn parse(raw:&str)->Result<Vec<App>>{
    if raw.len()>COMMAND_LIMIT{return Err("Catalog too large".into())}
    let value:serde_json::Value=serde_json::from_str(raw).map_err(|e|e.to_string())?;
    if value["schema"].as_u64()!=Some(1){return Err("Unsupported catalog schema".into())}
    let mut out=BTreeMap::new();
    for v in value["apps"].as_array().ok_or("Invalid apps array")?.iter().take(500){
        let Some(pkg)=v["package"].as_str().filter(|s|valid_package(s)) else {continue};
        let label:String=v["label"].as_str().unwrap_or(pkg).chars().filter(|c|!c.is_control()).take(160).collect();
        let icon=v["icon"].as_str().filter(|s|s.len()<=80000).filter(|s|{
            STANDARD.decode(s).is_ok_and(|b| b.len()>=24 && &b[..8]==b"\x89PNG\r\n\x1a\n" && &b[12..16]==b"IHDR" && b[16..24]==[0,0,0,80,0,0,0,80])
        }).unwrap_or("").to_owned();
        out.insert(pkg.to_owned(),App{package:pkg.into(),label:if label.trim().is_empty(){pkg.into()}else{label},icon});
    }
    Ok(out.into_values().collect())
}
pub async fn fetch(tools:&Tools,serial:&str)->Result<Vec<App>>{
    tools.authorize(serial).await?;
    let r=tools.adb(serial,&["shell","content","call","--uri","content://com.droiddesk.workspace.catalog","--method","refresh"],45).await?;
    if !r.contains("ok=true"){return Err("Install compatible Android APK and approve USB debugging".into())}
    parse(&tools.adb(serial,&["exec-out","run-as","com.droiddesk.workspace","cat","files/pc-app-catalog.json"],20).await?)
}
#[cfg(test)] mod tests {
 use super::*;
 #[test]fn strict(){let x=parse(r#"{"schema":1,"apps":[{"package":"com.demo.app","label":"Demo","icon":"not png"},{"package":"bad;cmd"}]}"#).unwrap();assert_eq!(x.len(),1);assert_eq!(x[0].icon,"");}
}
