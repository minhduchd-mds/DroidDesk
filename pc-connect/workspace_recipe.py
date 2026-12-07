"""Explicit local workspace recipes, no stored clipboard, serial or application data."""
import json
from pathlib import Path
from workspace_core import PKG
from desktop_state import LAYOUTS
MAX_APPS=4
def recipe(packages,layout):
    if layout not in LAYOUTS:raise ValueError("Invalid layout")
    if not isinstance(packages,list) or len(packages)>MAX_APPS:raise ValueError("Tối đa bốn ứng dụng.")
    out=[]
    for p in packages:
        if not isinstance(p,str) or not PKG.fullmatch(p) or p=="com.droiddesk.workspace":raise ValueError("Invalid app identifier")
        if p not in out:out.append(p)
    return {"schema":1,"apps":out,"layout":layout}
def read_recipe(path):
    p=Path(path)
    if p.stat().st_size>16384:raise ValueError("Workspace quá lớn.")
    x=json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(x,dict) or x.get("schema")!=1:raise ValueError("Workspace không hợp lệ.")
    return recipe(x.get("apps"),x.get("layout"))
def write_recipe(path,packages,layout):
    data=recipe(packages,layout)
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    return data
