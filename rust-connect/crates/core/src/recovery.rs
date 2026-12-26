use std::time::{Duration,Instant};
pub const MAX_RETRIES:u8=3;
#[derive(Default)]
pub struct Recovery{target:Option<String>,attempts:u8,next:Option<Instant>,was_ready:bool}
impl Recovery{
    pub fn enable(&mut self,target:String){self.target=Some(target);self.attempts=0;self.next=None;self.was_ready=true;}
    pub fn disable(&mut self){*self=Self::default()}
    pub fn target(&self)->Option<&str>{self.target.as_deref()}
    pub fn observe(&mut self,ready:bool,now:Instant)->Option<String>{
        let target=self.target.clone()?;
        if ready{self.was_ready=true;self.attempts=0;self.next=None;return None}
        if self.was_ready{self.was_ready=false;self.next=Some(now+Duration::from_secs(5));return None}
        if self.attempts>=MAX_RETRIES||!self.next.is_some_and(|t|now>=t){return None}
        self.attempts+=1;
        self.next=Some(now+Duration::from_secs(5*(1u64<<self.attempts)));
        Some(target)
    }
}
#[cfg(test)]mod tests{
use super::*;
#[test]fn retries_only_opted_in_address_and_stops(){
 let now=Instant::now();let mut r=Recovery::default();assert!(r.observe(false,now).is_none());
 r.enable("192.168.1.2:5555".into());assert!(r.observe(false,now).is_none());
 assert!(r.observe(false,now+Duration::from_secs(4)).is_none());
 for t in [5,15,35]{assert_eq!(r.observe(false,now+Duration::from_secs(t)).as_deref(),Some("192.168.1.2:5555"));}
 assert!(r.observe(false,now+Duration::from_secs(100)).is_none());
 r.observe(true,now+Duration::from_secs(101));assert!(r.observe(false,now+Duration::from_secs(102)).is_none());
 assert!(r.observe(false,now+Duration::from_secs(107)).is_some());r.disable();assert!(r.observe(false,now+Duration::from_secs(200)).is_none());
}
}
