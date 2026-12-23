#!/usr/bin/env python3
"""Local opt-in developer tools. Requires trusted ADB authorization; no root or global settings edits."""
import argparse, shutil, subprocess, sys, re

def run(args):
    if not shutil.which(args[0]):
        raise SystemExit(f"Missing {args[0]} on PATH. Install it from the official upstream.")
    subprocess.run(args, check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial",help="ADB device serial (optional for exactly one device)")
    sub=parser.add_subparsers(dest="mode",required=True)
    sub.add_parser("diagnose",help="Read-only system display diagnostics; may contain device information")
    pc=sub.add_parser("pc",help="Start scrcpy virtual display, requires current scrcpy and Android 10+")
    pc.add_argument("--size",default="1920x1080/160")
    pc.add_argument("--empty",action="store_true",help="Do not start the DroidDesk controller")
    info=sub.add_parser("display-info",help="Read size and density of a selected display via ADB")
    info.add_argument("display",type=int)
    sub.add_parser("tasks",help="Read-only activity/task diagnostic; review before sharing")
    launch=sub.add_parser("launch",help="Request a real freeform task using Android shell; OEM dependent")
    launch.add_argument("display",type=int); launch.add_argument("component",help="package/full.activity.Class")
    args=parser.parse_args()
    adb=["adb"]+(["-s",args.serial] if args.serial else [])
    if args.mode=="diagnose":
        for cmd in (["shell","pm","list","features"],["shell","dumpsys","display"],["shell","dumpsys","usb"]): run(adb+cmd)
    elif args.mode=="pc":
        if not re.fullmatch(r"[1-9][0-9]{2,3}x[1-9][0-9]{2,3}(?:/[1-9][0-9]{1,3})?",args.size): parser.error("Use WIDTHxHEIGHT[/DPI]")
        run(["scrcpy"]+(["--serial",args.serial] if args.serial else [])+["--new-display="+args.size]+([] if args.empty else ["--start-app=com.droiddesk.workspace"]))
    elif args.mode=="display-info":
        if args.display < 0: parser.error("Invalid display ID")
        for prop in ("size","density"): run(adb+["shell","wm",prop,"-d",str(args.display)])
    elif args.mode=="tasks":
        run(adb+["shell","dumpsys","activity","activities"])
    elif args.mode=="launch":
        if args.display < 0 or not re.fullmatch(r"[A-Za-z0-9_.]+/[A-Za-z0-9_.$]+",args.component): parser.error("Invalid display ID or explicit component")
        run(adb+["shell","am","start","--display",str(args.display),"--windowingMode","5","-n",args.component])

if __name__=="__main__":
    try: main()
    except subprocess.CalledProcessError as exc: sys.exit(f"Command failed: {exc.returncode}. Check ADB authorization, installed app and OEM support.")
