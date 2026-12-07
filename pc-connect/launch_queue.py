"""Bounded foreground launch queue; request is tied to the selected device."""
import time
class LaunchQueue:
    def __init__(self):self.items={}
    def put(self,serial,pkg,resolution,test=False,now=None):
        if not serial:return False
        key=(serial,pkg)
        if key in self.items:return True
        if len(self.items)>=8:return False
        self.items[key]=(resolution,test,(time.monotonic() if now is None else now)+20)
        return True
    def take(self,serial,ready,now=None):
        t=time.monotonic() if now is None else now
        for k,v in list(self.items.items()):
            if k[0]!=serial or not ready or t>=v[2]:self.items.pop(k)
        if not self.items:return None
        key=next(iter(self.items));resolution,test,_=self.items.pop(key)
        return key[1],resolution,test
    def clear(self):self.items.clear()
