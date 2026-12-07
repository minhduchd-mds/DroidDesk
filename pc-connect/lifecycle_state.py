"""In-memory lifecycle registry. No persisted force-stop permissions or deferred stop commands."""
from lifecycle_policy import PKG,eligible_package
class Lifecycle:
    def __init__(self):
        self.records={}
        self.allowed=set()
        self.closing={}
    def started(self,key):
        if not PKG.fullmatch(key[1]) or key[1]=="com.droiddesk.workspace":return
        self.records[key]={"state":"streaming","pids":None,"pss_kib":None,"warning":False}
        self.closing.pop(key,None)
    def allow(self,key,value=True):
        if not value:self.allowed.discard(key);return
        if key not in self.records or not eligible_package(key[1]):raise ValueError("Chỉ cấp phép ứng dụng media do DroidDesk đã mở.")
        self.allowed.add(key)
    def mark_close(self,key,reason):
        self.closing[key]=reason
    def ended(self,key,code,connected):
        reason=self.closing.pop(key,"window")
        if key not in self.records:return False
        self.records[key].update(state="stream closed" if connected else "disconnected",pids=None,pss_kib=None,warning=False)
        return connected and key in self.allowed and reason in ("window","user") and (code==0 or reason=="user")
    def observed(self,key,data,stopped=False):
        if key in self.records:
            self.records[key].update(data)
            if self.records[key]["state"]!="streaming":
                self.records[key]["state"]="no matching process" if not data["pids"] else "process remains"
    def disconnect(self,serial):
        self.allowed={k for k in self.allowed if k[0]!=serial}
        for key,record in self.records.items():
            if key[0]==serial:
                self.mark_close(key,"disconnect")
                record.update(state="disconnected",pids=None,pss_kib=None,warning=False)
    def can_stop(self,key):
        return key in self.records and key in self.allowed and eligible_package(key[1]) and self.records[key]["state"] not in ("streaming","disconnected")
