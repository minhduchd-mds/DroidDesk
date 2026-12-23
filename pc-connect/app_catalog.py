"""Validated launcher metadata; only PNG icons from the paired Android device."""
import base64,binascii,json,re,struct,time
PKG=re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
MAX_CATALOG=8_000_000
def parse_catalog(raw):
    if len(raw.encode("utf-8"))>MAX_CATALOG: raise ValueError("Catalog too large")
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get("schema")!=1 or not isinstance(data.get("apps"),list):raise ValueError("Unsupported catalog")
    result={}
    for app in data["apps"][:500]:
        if not isinstance(app,dict):continue
        pkg=app.get("package")
        if not isinstance(pkg,str) or not PKG.fullmatch(pkg):continue
        label=app.get("label")
        label="".join(c for c in label if c.isprintable()).strip()[:160] if isinstance(label,str) else ""
        icon=app.get("icon","")
        if not isinstance(icon,str) or len(icon)>80000:icon=""
        if icon:
            try:
                b=base64.b64decode(icon,validate=True)
                if len(b)<24 or b[:8]!=b"\x89PNG\r\n\x1a\n" or b[12:16]!=b"IHDR" or struct.unpack(">II",b[16:24])!=(80,80):icon=""
            except (ValueError,binascii.Error,struct.error):icon=""
        result[pkg]={"label":label or pkg,"icon":icon}
    return result
def fetch_catalog(run,adb,serial):
    out=run([adb,"-s",serial,"shell","content","call","--uri","content://com.droiddesk.workspace.catalog","--method","refresh"],timeout=45)
    if not re.search(r"\bok=true\b",out):raise RuntimeError("Catalog unavailable: install Android v0.11 and approve ADB.")
    raw=run([adb,"-s",serial,"exec-out","content","read","--uri","content://com.droiddesk.workspace.catalog/pc-app-catalog.json"],timeout=20)
    return parse_catalog(raw)
def app_title(catalog,pkg):
    return catalog.get(pkg,{}).get("label") or pkg
def app_order(packages,catalog,query=""):
    q=query.casefold().strip()
    return sorted({p for p in packages if q in p.casefold() or q in app_title(catalog,p).casefold()},key=lambda p:(app_title(catalog,p).casefold(),p))
