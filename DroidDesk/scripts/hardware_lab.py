#!/usr/bin/env python3
"""Local ADB evidence capture. No automatic setting changes, rooting or uploads."""
import argparse
from pathlib import Path
import json
import subprocess
import datetime
import sys

COMMANDS = {
    'display.txt': ['dumpsys','display'],
    'usb.txt': ['dumpsys','usb'],
    'window-displays.txt': ['dumpsys','window','displays'],
    'activity-tasks.txt': ['dumpsys','activity','activities'],
    'root-tasks.txt': ['am','stack','list'],
    'input.txt': ['dumpsys','input'],
    'features.txt': ['pm','list','features'],
}

def adb_prefix(serial):
    return ['adb'] + (['-s',serial] if serial else [])

def capture(serial,output,runner=subprocess.run):
    output=Path(output); output.mkdir(parents=True,exist_ok=False)
    metadata={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':{},'warning':'Raw Android evidence: review private information before sharing. No automatic hardware pass.'}
    for name,cmd in COMMANDS.items():
        try:
            result=runner(adb_prefix(serial)+['shell']+cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=20)
            (output/name).write_text(result.stdout+'\n--- STDERR ---\n'+result.stderr,encoding='utf-8')
            metadata['commands'][name]={'exit':result.returncode,'status':'captured' if result.returncode==0 else 'failed'}
        except (OSError,subprocess.TimeoutExpired) as exc:
            metadata['commands'][name]={'status':'unavailable','error':type(exc).__name__}
    (output/'manifest.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    return all(item['status']=='captured' for item in metadata['commands'].values())

def valid_bounds(task,bounds):
    l,t,r,b=bounds
    return task>=0 and 0<=l<r<=16384 and 0<=t<b<=16384

def resize(serial,task,bounds,confirmed,runner=subprocess.run):
    if not confirmed or not valid_bounds(task,bounds): raise ValueError('Require explicit --confirm, task ID and valid nonnegative bounds')
    # Only caller-selected task; permission and actual windowing are decided by the OS.
    return runner(adb_prefix(serial)+['shell','am','task','resize',str(task)]+list(map(str,bounds)),timeout=20,check=False).returncode

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--serial');sub=p.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('capture');c.add_argument('output',help='New output directory (will not overwrite)')
    r=sub.add_parser('resize',help='Request a resize of an explicitly chosen real Android task');r.add_argument('task',type=int);r.add_argument('bounds',nargs=4,type=int,metavar='PX');r.add_argument('--confirm',action='store_true')
    a=p.parse_args()
    if a.mode=='capture':
        if not capture(a.serial,a.output): sys.exit('Partial capture; inspect manifest.json. No pass inferred.')
        print('Capture complete; inspect dumpsys for actual display, mode and bounds. No pass inferred.')
    else:
        try: status=resize(a.serial,a.task,a.bounds,a.confirm)
        except ValueError as e: p.error(str(e))
        if status: sys.exit(status)
        print('Resize request returned 0; capture again to verify actual mode and bounds.')

if __name__=='__main__':main()
