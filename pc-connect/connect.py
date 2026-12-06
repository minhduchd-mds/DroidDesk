"""DroidDesk Connect: local-only desktop companion. Requires official adb and scrcpy."""
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from pathlib import Path

PACKAGE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
RESOLUTIONS = ("1280x800/160", "1920x1080/240", "720x1280/240")

def devices_from_output(output):
    return [line.split()[0] for line in output.splitlines()
            if len(line.split()) >= 2 and line.split()[1] == "device"]

def packages_from_output(output):
    return sorted({line[8:].strip() for line in output.splitlines()
                   if line.startswith("package:") and PACKAGE.fullmatch(line[8:].strip())})

def app_command(scrcpy, serial, package, resolution, flags, audio=False):
    if not serial or not PACKAGE.fullmatch(package) or resolution not in RESOLUTIONS:
        raise ValueError("Select an authorized device, a valid package and a supported size.")
    if not all(f in flags for f in ("--new-display", "--start-app")):
        raise ValueError("Install a current official scrcpy with virtual display support.")
    args = [scrcpy, "--serial="+serial, "--new-display="+resolution,
            "--start-app="+package, "--window-title=DroidDesk | "+package]
    if "--no-vd-destroy-content" in flags:
        args.append("--no-vd-destroy-content")
    if "--flex-display" in flags:
        args.append("--flex-display")
    if not audio:
        args.append("--no-audio")
    return args

def find_tools():
    home = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    suffix = ".exe" if os.name == "nt" else ""
    candidates = [home / "tools", home]
    def locate(name):
        for directory in candidates:
            p = directory / (name + suffix)
            if p.is_file():
                return str(p.resolve())
        return shutil.which(name)
    return locate("adb"), locate("scrcpy")

def run(args, timeout=20):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          timeout=timeout, encoding="utf-8", errors="replace").stdout

class Connect(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DroidDesk Connect")
        self.geometry("860x620")
        self.minsize(720, 490)
        self.configure(bg="#172333")
        self.adb, self.scrcpy = find_tools()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.results = Queue()
        self.processes = {}
        self.packages = []
        self.busy = False
        self.serial = tk.StringVar()
        self.search = tk.StringVar()
        self.resolution = tk.StringVar(value=RESOLUTIONS[0])
        self.audio = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Connect an authorized Android device.")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#172333")
        style.configure("TLabel", background="#172333", foreground="#e4edf9", font=("Arial", 11))
        style.configure("TButton", padding=8)
        style.configure("TCheckbutton", background="#172333", foreground="#e4edf9")
        body = ttk.Frame(self, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="DroidDesk Connect", font=("Arial", 23, "bold")).pack(anchor="w")
        ttk.Label(body, text="Android applications • Windows / macOS • USB / paired Wi-Fi").pack(anchor="w", pady=(4,18))
        row = ttk.Frame(body); row.pack(fill="x")
        self.devices = ttk.Combobox(row, textvariable=self.serial, state="readonly", width=29)
        self.devices.pack(side="left", fill="x", expand=True)
        self.devices.bind("<<ComboboxSelected>>", lambda e: self.device_changed())
        ttk.Button(row, text="Refresh devices", command=self.refresh).pack(side="left", padx=6)
        ttk.Button(row, text="Load apps", command=self.refresh_apps).pack(side="left")
        ttk.Label(body, text="Search package name").pack(anchor="w", pady=(16,4))
        ttk.Entry(body, textvariable=self.search).pack(fill="x")
        self.search.trace_add("write", lambda *_: self.filter_apps())
        self.apps = tk.Listbox(body, bg="#23354b", fg="#e5eefb", selectbackground="#4679a6",
                               relief="flat", font=("Arial", 12), activestyle="none")
        self.apps.pack(fill="both", expand=True, pady=8)
        self.apps.bind("<Double-Button-1>", lambda e: self.open_app())
        row = ttk.Frame(body); row.pack(fill="x")
        ttk.Combobox(row, textvariable=self.resolution, values=RESOLUTIONS, state="readonly", width=19).pack(side="left")
        ttk.Checkbutton(row, text="Audio", variable=self.audio).pack(side="left", padx=8)
        ttk.Button(row, text="Open selected app", command=self.open_app).pack(side="right", padx=3)
        ttk.Button(row, text="Mirror phone", command=self.mirror).pack(side="right", padx=3)
        ttk.Label(body, textvariable=self.status, wraplength=780).pack(anchor="w", pady=(14,0))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(150, self.drain)
        self.refresh()

    def submit(self, work, done):
        if self.busy:
            return
        self.busy = True
        self.status.set("Working…")
        def worker():
            try:
                self.results.put((done, work(), None))
            except Exception as exc:
                self.results.put((done, None, str(exc)))
        self.pool.submit(worker)

    def drain(self):
        while not self.results.empty():
            done, value, error = self.results.get()
            self.busy = False
            if error:
                self.status.set(error)
            else:
                done(value)
        for key, p in list(self.processes.items()):
            if p.poll() is not None:
                del self.processes[key]
                self.status.set("Window closed: " + key[1] + " (exit " + str(p.returncode) + ")")
        self.after(150, self.drain)

    def refresh(self):
        if not self.adb or not self.scrcpy:
            self.adb, self.scrcpy = find_tools()
        if not self.adb or not self.scrcpy:
            self.status.set("Install official scrcpy and adb, then reopen or refresh. See README.")
            return
        def done(items):
            self.devices["values"] = items
            if self.serial.get() not in items:
                self.serial.set(items[0] if len(items)==1 else "")
            self.packages = []
            self.filter_apps()
            self.status.set("Select an authorized device." if items else "No authorized devices. Unlock phone and approve USB debugging or pair Wi-Fi.")
            if self.serial.get():
                self.refresh_apps()
        self.submit(lambda: devices_from_output(run([self.adb,"devices"])), done)

    def device_changed(self):
        self.packages = []
        self.filter_apps()
        self.refresh_apps()

    def refresh_apps(self):
        serial = self.serial.get()
        if not serial or not self.adb:
            return
        def done(items):
            if serial != self.serial.get():
                return
            self.packages = items
            self.filter_apps()
            self.status.set(str(len(items)) + " installed packages. Non-launchable packages may refuse to open.")
        self.submit(lambda: packages_from_output(run([self.adb,"-s",serial,"shell","pm","list","packages"])), done)

    def filter_apps(self):
        self.apps.delete(0, "end")
        q = self.search.get().lower().strip()
        for package in self.packages:
            if q in package.lower():
                self.apps.insert("end", package)

    def start_window(self, key, cmd):
        if key in self.processes:
            self.status.set("This session is already open; use its existing window.")
            return
        try:
            self.processes[key] = subprocess.Popen(cmd, shell=False, env={**os.environ, "ADB": self.adb})
            self.status.set("Window requested: "+key[1]+". Actual launch depends on Android support.")
        except OSError as exc:
            self.status.set(str(exc))

    def open_app(self):
        selection = self.apps.curselection()
        serial = self.serial.get()
        if self.busy or not selection or not serial or not self.scrcpy:
            self.status.set("Select a device and app.")
            return
        package = self.apps.get(selection[0])
        res, audio = self.resolution.get(), self.audio.get()
        def make():
            return app_command(self.scrcpy,serial,package,res,run([self.scrcpy,"--help"]),audio)
        self.submit(make, lambda cmd: self.start_window((serial,package),cmd))

    def mirror(self):
        serial = self.serial.get()
        if serial and self.scrcpy:
            self.start_window((serial,"phone"),[self.scrcpy,"--serial="+serial,"--window-title=DroidDesk | Phone"])

    def close(self):
        if self.processes and not messagebox.askyesno("Exit", "Close launcher? Existing scrcpy windows will remain open."):
            return
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()

if __name__ == "__main__":
    Connect().mainloop()
