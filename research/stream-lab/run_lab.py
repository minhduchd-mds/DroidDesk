"""Explicit standalone lab launcher, no changes to installed Connect tools."""
import argparse,os,re,subprocess,sys
from pathlib import Path
VERSION="5.0.1-ddlab.2"
PKG=re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
def build_args(root,serial,package,suspend=False,adaptive=False):
    if not serial or len(serial)>200 or any(c.isspace() or ord(c)<32 for c in serial):raise ValueError("Specify authorized ADB serial")
    if not PKG.fullmatch(package):raise ValueError("Specify an installed app package")
    exe=root/("scrcpy.exe" if os.name=="nt" else "scrcpy")
    server=root/"scrcpy-server"
    if not exe.is_file() or not server.is_file():raise ValueError("Extract complete matched lab bundle")
    env=os.environ.copy()
    env["SCRCPY_SERVER_PATH"]=str(server.resolve())
    adb=root/("adb.exe" if os.name=="nt" else "adb")
    if adb.is_file():env["ADB"]=str(adb.resolve())
    env["DROIDDESK_LAB_SUSPEND"]="1" if suspend else "0"
    env["DROIDDESK_LAB_ADAPTIVE"]="1" if adaptive else "0"
    args=[str(exe.resolve()),"--serial="+serial,"--new-display=720x1280/240","--start-app="+package,
        "--max-fps=30","--video-bit-rate=2M","--no-audio","--print-fps","--verbosity=info"]
    return args,env
def main():
    p=argparse.ArgumentParser(description="EXPERIMENTAL engine — use a disposable task, not stable Connect")
    p.add_argument("--serial",required=True);p.add_argument("--package",required=True)
    p.add_argument("--suspend",action="store_true");p.add_argument("--adaptive",action="store_true")
    p.add_argument("--accept-experimental",action="store_true")
    a=p.parse_args()
    if not a.accept_experimental:p.error("Read README-LAB.md and explicitly accept experimental risk")
    root=Path(__file__).resolve().parent
    cmd,env=build_args(root,a.serial,a.package,a.suspend,a.adaptive)
    version=subprocess.run([cmd[0],"--version"],env=env,capture_output=True,text=True,timeout=15,check=True)
    if VERSION not in version.stdout:raise SystemExit("Not the matched experimental client; refusing to start")
    print("Experimental session: no auto fallback/relaunch; close and use stable Connect separately.",flush=True)
    return subprocess.call(cmd,env=env,cwd=root)
if __name__=="__main__":sys.exit(main())
