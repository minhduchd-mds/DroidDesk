"""Build Rust portable Alpha with pinned official ADB and scrcpy; Python is build-only."""
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

VERSION = "v5.0.1"
ASSETS = {
    "Windows-x64": ("scrcpy-win64-v5.0.1.zip", "b12a2c4ee8be317422451fc7dcf8ee20a71b5ea7ef9ad73ddd825a25316227a5"),
    "macOS-arm64": ("scrcpy-macos-aarch64-v5.0.1.tar.gz", "33611e51977a8289e2e124b220f727895181ef2eb9060e0987a4dc2db9cf0d6b"),
    "macOS-x64": ("scrcpy-macos-x86_64-v5.0.1.tar.gz", "31a5467a9e907f162b093267cbbab1276b15c6e709c2ea8159566a8d165beb50"),
}
BASE = "https://github.com/Genymobile/scrcpy/releases/download/" + VERSION + "/"

def main(target):
    name, expected = ASSETS[target]
    root = pathlib.Path(__file__).resolve().parent
    out = root / ("DroidDesk-Rust-0.18.2-All-in-One-" + target + ".zip")
    windows = target.startswith("Windows")
    ext = ".exe" if windows else ""
    with tempfile.TemporaryDirectory() as temp:
        tmp = pathlib.Path(temp)
        archive = tmp / name
        with urllib.request.urlopen(BASE + name, timeout=90) as response, archive.open("wb") as f:
            total = 0
            while chunk := response.read(65536):
                total += len(chunk)
                if total > 128 * 1024 * 1024: raise RuntimeError("Archive exceeds budget")
                f.write(chunk)
        with archive.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()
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
        bundle = tmp / "DroidDesk-Rust"
        bundle.mkdir()
        shutil.copytree(source, bundle / "tools")
        tools = bundle / "tools"
        adb, scrcpy = tools / ("adb" + ext), tools / ("scrcpy" + ext)
        assert adb.is_file() and scrcpy.is_file()
        assert (tools / "scrcpy-server").is_file(), "Missing server"
        subprocess.run([str(adb), "version"], cwd=tools, check=True, timeout=20)
        subprocess.run([str(scrcpy), "--version"], cwd=tools, check=True, timeout=20)
        help_text = subprocess.check_output([str(scrcpy), "--help"], cwd=tools, text=True, timeout=20)
        assert all(flag in help_text for flag in ("--new-display","--start-app","--hwdec","--no-video","--no-control","--audio-buffer","--print-fps"))
        exe = root / "target" / "release" / ("droiddesk-connect" + ext)
        shutil.copy2(exe, bundle / exe.name)
        shutil.copy2(root / "README.md", bundle / "README.md")
        if (root / "Cargo.lock").is_file():
            shutil.copy2(root / "Cargo.lock", bundle / "Cargo.lock")
        subprocess.run([str(bundle / exe.name), "--self-test"], cwd=bundle, check=True, timeout=60)
        (bundle / "THIRD-PARTY.txt").write_text(
            "Unmodified official scrcpy distribution: " + BASE + name + "\n"
            "SHA256: " + expected + "\n"
            "Source and license: https://github.com/Genymobile/scrcpy/tree/" + VERSION + "\n"
            "Original dependency license notices are preserved in tools/.\n"
            "ADB source: https://android.googlesource.com/platform/packages/modules/adb/\n",
            encoding="utf-8")
        if not windows:
            launcher = bundle / "Launch-DroidDesk.command"
            launcher.write_text('#!/bin/bash\ncd "$(dirname "$0")"\nexec ./droiddesk-connect\n')
            launcher.chmod(0o755)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(bundle.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(tmp))
        print(out, out.stat().st_size)

if __name__ == "__main__":
    main(sys.argv[1])
