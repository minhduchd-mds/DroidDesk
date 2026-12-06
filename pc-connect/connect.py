"""DroidDesk Connect: local-only desktop companion. Requires official adb and scrcpy."""
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import ipaddress
import tempfile
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from pathlib import Path

PACKAGE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
RESOLUTIONS = ("1280x800/160", "1920x1080/240", "720x1280/240")

def device_states(output):
    states = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] in ("device", "offline", "unauthorized", "recovery", "sideload", "bootloader"):
            states[fields[0]] = fields[1]
    return states

def devices_from_output(output):
    return [serial for serial, state in device_states(output).items() if state == "device"]

def endpoint(value):
    host, sep, port = value.strip().rpartition(":")
    if not sep or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError("Enter IPv4:port or [IPv6]:port from Android Wireless debugging.")
    address = ipaddress.ip_address(host.strip("[]"))
    if address.is_multicast or address.is_unspecified or address.is_loopback:
        raise ValueError("Invalid phone IP address.")
    return ("[" + str(address) + "]" if address.version == 6 else str(address)) + ":" + str(int(port))

def pair_command(adb, address, code):
    if not re.fullmatch(r"[0-9]{6}", code):
        raise ValueError("Enter the six-digit pairing code.")
    return [adb, "pair", endpoint(address)]

def connection_summary(states):
    ready = sum(s == "device" for s in states.values())
    unauthorized = sum(s == "unauthorized" for s in states.values())
    offline = sum(s == "offline" for s in states.values())
    return f"{ready} ready · {unauthorized} awaiting approval · {offline} offline"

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

def run(args, timeout=20, input_text=None):
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    result = subprocess.run(args, capture_output=True, text=True, input=input_text,
                            timeout=timeout, encoding="utf-8", errors="replace", **options)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Command failed").strip()[:1000])
    return result.stdout

class Connect(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DroidDesk Connect 0.2 · All-in-One")
        self.geometry("860x620")
        self.minsize(720, 490)
        self.configure(bg="#172333")
        self.adb, self.scrcpy = find_tools()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.results = Queue()
        self.processes = {}
        self.packages = []
        self.busy = False
        self.states = {}
        self.loaded_serial = None
        self.connection = tk.StringVar(value="Checking bundled tools…")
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
        ttk.Label(body, text="DroidDesk Connect · All-in-One", font=("Arial", 23, "bold")).pack(anchor="w")
        ttk.Label(body, text="Android applications • Windows / macOS • USB / paired Wi-Fi").pack(anchor="w", pady=(4,18))
        row = ttk.Frame(body); row.pack(fill="x")
        self.devices = ttk.Combobox(row, textvariable=self.serial, state="readonly", width=29)
        self.devices.pack(side="left", fill="x", expand=True)
        self.devices.bind("<<ComboboxSelected>>", lambda e: self.device_changed())
        ttk.Button(row, text="Refresh devices", command=self.refresh).pack(side="left", padx=6)
        ttk.Button(row, text="Load apps", command=self.refresh_apps).pack(side="left")
        ttk.Label(body, textvariable=self.connection, foreground="#9cdcbf").pack(anchor="w", pady=(12,4))
        actions = ttk.Frame(body); actions.pack(fill="x")
        ttk.Button(actions, text="Pair Wi-Fi", command=self.pair_wifi).pack(side="left")
        ttk.Button(actions, text="Connect Wi-Fi", command=self.connect_wifi).pack(side="left", padx=5)
        ttk.Button(actions, text="Test connection", command=self.test_connection).pack(side="left")
        ttk.Button(actions, text="Test app window", command=self.test_window).pack(side="left", padx=5)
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
        self.after(3000, self.auto_refresh)

    def submit(self, work, done, quiet=False):
        if self.busy:
            return
        self.busy = True
        if not quiet:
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
            process, log = p
            if process.poll() is not None:
                del self.processes[key]
                log.seek(0)
                details = log.read().decode("utf-8", errors="replace").strip().splitlines()
                log.close()
                suffix = (" · " + details[-1][:300]) if details and process.returncode else ""
                self.status.set("Window closed: " + key[1] + " (exit " + str(process.returncode) + ")" + suffix)
        self.after(150, self.drain)

    def auto_refresh(self):
        if not self.busy:
            self.refresh(quiet=True)
        self.after(3000, self.auto_refresh)

    def refresh(self, quiet=False):
        if not self.adb or not self.scrcpy:
            self.adb, self.scrcpy = find_tools()
        if not self.adb or not self.scrcpy:
            self.connection.set("Bundled tools missing. Extract the entire ZIP and keep tools beside Connect.")
            return
        def done(states):
            changed = states != self.states
            self.states = states
            items = [s for s, state in states.items() if state == "device"]
            old = self.serial.get()
            self.devices["values"] = items
            if old not in items:
                self.serial.set(items[0] if len(items)==1 else "")
            self.connection.set(connection_summary(states))
            if old != self.serial.get() or self.loaded_serial != self.serial.get():
                self.packages = []
                self.filter_apps()
                self.loaded_serial = None
                if self.serial.get():
                    self.refresh_apps()
            if changed or not quiet:
                if "unauthorized" in states.values():
                    self.status.set("Unlock phone and approve this computer's USB debugging fingerprint.")
                elif not items:
                    self.status.set("No authorized phone: check data cable, USB debugging and OEM driver.")
                else:
                    self.status.set("Device authorized. Choose an app or Test connection.")
        self.submit(lambda: device_states(run([self.adb,"devices","-l"])), done, quiet=quiet)

    def pair_wifi(self):
        if self.busy or not self.adb: return
        address = simpledialog.askstring("Wi-Fi pairing", "Phone → Wireless debugging → Pair with code: IP:pairing port", parent=self)
        if not address: return
        code = simpledialog.askstring("Pairing code", "Six-digit code displayed on phone", parent=self, show="*")
        if not code: return
        try:
            cmd = pair_command(self.adb, address, code)
        except ValueError as exc:
            self.status.set(str(exc)); return
        def work():
            output = run(cmd, input_text=code+"\n")
            if "Successfully paired" not in output:
                raise RuntimeError("Pairing not confirmed. Check the phone and pairing port.")
            return "Pairing confirmed. Use Connect Wi-Fi with the separate debugging port."
        self.submit(work, self.status.set)

    def connect_wifi(self):
        if self.busy or not self.adb: return
        address = simpledialog.askstring("Wi-Fi connection", "Phone → Wireless debugging: IP address & debugging port (not pairing port)", parent=self)
        if not address: return
        try:
            address = endpoint(address)
        except ValueError as exc:
            self.status.set(str(exc)); return
        self.submit(lambda: run([self.adb,"connect",address]), lambda out: (self.status.set(out.strip()), self.refresh(quiet=True)))

    def test_connection(self):
        serial = self.serial.get()
        if not serial or not self.adb or not self.scrcpy:
            self.status.set("Authorize and select an Android phone first."); return
        def work():
            state = run([self.adb,"-s",serial,"get-state"]).strip()
            model = run([self.adb,"-s",serial,"shell","getprop","ro.product.model"]).strip()
            sdk = run([self.adb,"-s",serial,"shell","getprop","ro.build.version.sdk"]).strip()
            flags = run([self.scrcpy,"--help"])
            if state != "device": raise RuntimeError("Device is no longer authorized.")
            supported = all(f in flags for f in ("--new-display","--start-app"))
            return f"ADB authorized · {model} · Android API {sdk} · virtual display CLI: {'available' if supported else 'missing'}. Physical window not verified; use Test app window."
        self.submit(work, self.status.set)

    def test_window(self):
        serial = self.serial.get()
        if self.busy or not serial or not self.scrcpy: return
        resolution = self.resolution.get()
        self.submit(lambda: app_command(self.scrcpy,serial,"com.android.settings",resolution,run([self.scrcpy,"--help"])),
                    lambda cmd: self.start_window((serial,"com.android.settings"),cmd))

    def device_changed(self):
        self.packages = []
        self.loaded_serial = None
        self.filter_apps()
        self.refresh_apps()

    def refresh_apps(self):
        serial = self.serial.get()
        if not serial or not self.adb:
            return
        def done(items):
            if serial != self.serial.get():
                return
            self.loaded_serial = serial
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
            log = tempfile.TemporaryFile()
            try:
                process = subprocess.Popen(cmd, shell=False, env={**os.environ, "ADB": self.adb}, cwd=str(Path(self.scrcpy).parent), stdout=log, stderr=subprocess.STDOUT, **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
            except OSError:
                log.close()
                raise
            self.processes[key] = (process, log)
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
        for process, log in self.processes.values():
            log.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()

if __name__ == "__main__":
    Connect().mainloop()
