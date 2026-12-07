"""Build an offline portable distribution from pinned official scrcpy archives."""
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

VERSION = "v3.3.4"
ASSETS = {
    "Windows-x64": ("scrcpy-win64-v3.3.4.zip", "d8a155b7c180b7ca4cdadd40712b8750b63f3aab48cb5b8a2a39ac2d0d4c5d38"),
    "macOS-arm64": ("scrcpy-macos-aarch64-v3.3.4.tar.gz", "8fef43520405dd523c74e1530ac68febcc5a405ea89712c874936675da8513dd"),
    "macOS-x64": ("scrcpy-macos-x86_64-v3.3.4.tar.gz", "cf9b3453a33279b6009dfb256b1a84c374bd4c30a71edd74bacab28d72a5d929"),
}
BASE = "https://github.com/Genymobile/scrcpy/releases/download/" + VERSION + "/"

def main(target):
    name, expected = ASSETS[target]
    root = pathlib.Path(__file__).resolve().parent
    out = root / ("DroidDeskConnect-All-in-One-" + target + ".zip")
    windows = target.startswith("Windows")
    ext = ".exe" if windows else ""
    with tempfile.TemporaryDirectory() as temp:
        tmp = pathlib.Path(temp)
        archive = tmp / name
        with urllib.request.urlopen(BASE + name, timeout=90) as response, archive.open("wb") as f:
            shutil.copyfileobj(response, f)
        actual = hashlib.sha256(archive.read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError("Official dependency SHA-256 mismatch")
        unpack = tmp / "unpack"
        unpack.mkdir()
        if windows:
            with zipfile.ZipFile(archive) as z:
                for member in z.infolist():
                    if not (unpack / member.filename).resolve().is_relative_to(unpack.resolve()):
                        raise RuntimeError("Unsafe path")
                z.extractall(unpack)
        else:
            with tarfile.open(archive) as t:
                t.extractall(unpack, filter="data")
        candidates = list(unpack.rglob("scrcpy" + ext))
        if len(candidates) != 1:
            raise RuntimeError("Unexpected scrcpy archive layout")
        source = candidates[0].parent
        bundle = tmp / "DroidDeskConnect"
        bundle.mkdir()
        shutil.copytree(source, bundle / "tools")
        tools = bundle / "tools"
        adb, scrcpy = tools / ("adb" + ext), tools / ("scrcpy" + ext)
        assert adb.is_file() and scrcpy.is_file()
        assert (tools / "scrcpy-server").is_file(), "Missing server"
        subprocess.run([str(adb), "version"], cwd=tools, check=True, timeout=20)
        subprocess.run([str(scrcpy), "--version"], cwd=tools, check=True, timeout=20)
        help_text = subprocess.check_output([str(scrcpy), "--help"], cwd=tools, text=True, timeout=20)
        assert "--new-display" in help_text and "--start-app" in help_text
        exe = root / "dist" / ("DroidDeskConnect" + ext)
        shutil.copy2(exe, bundle / exe.name)
        for file in ("README.md", "connect.py", "test_connect.py", "package_all.py", "workspace_core.py", "native_workspace.py", "test_workspace.py", "app_catalog.py", "test_catalog.py", "lifecycle_policy.py", "process_inspector.py", "lifecycle_state.py", "lifecycle_ui.py", "test_lifecycle.py", "stream_quality.py", "stream_metrics.py", "quality_ui.py", "test_quality.py"):
            shutil.copy2(root / file, bundle / file)
        (bundle / "THIRD-PARTY.txt").write_text(
            "Unmodified official scrcpy distribution: " + BASE + name + "\n"
            "SHA256: " + expected + "\n"
            "Source and license: https://github.com/Genymobile/scrcpy/tree/" + VERSION + "\n"
            "Original dependency license notices are preserved in tools/.\n"
            "ADB source: https://android.googlesource.com/platform/packages/modules/adb/\n",
            encoding="utf-8")
        if not windows:
            launcher = bundle / "Launch-DroidDesk.command"
            launcher.write_text('#!/bin/bash\ncd "$(dirname "$0")"\nexec ./DroidDeskConnect\n')
            launcher.chmod(0o755)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(bundle.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(tmp))
        print(out, out.stat().st_size)

if __name__ == "__main__":
    main(sys.argv[1])
