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
        assert all(flag in help_text for flag in ("--new-display","--start-app","--hwdec","--no-video","--no-control","--audio-buffer","--print-fps"))
        exe = root / "dist" / ("DroidDeskConnect" + ext)
        shutil.copy2(exe, bundle / exe.name)
        for file in ("README.md", "connect.py", "test_connect.py", "package_all.py", "workspace_core.py", "test_workspace.py", "app_catalog.py", "test_catalog.py", "lifecycle_policy.py", "process_inspector.py", "lifecycle_state.py", "lifecycle_ui.py", "test_lifecycle.py", "stream_quality.py", "stream_metrics.py", "quality_ui.py", "test_quality.py", "host_media.py", "adaptive_scheduler.py", "test_scheduler.py", "desktop_design.py", "desktop_state.py", "finder_core.py", "test_desktop.py", "window_native.py", "workspace_recipe.py", "file_transfer.py", "test_advanced.py", "ultra_engine.py", "ultra_report.py", "test_ultra.py", "test_mxui_tokens.py", "QUICK-TEST.md", "launch_compat.py", "launch_queue.py", "test_launch_regression.py", "desktop_audio.py", "finder_window.py", "test_desktop_audio.py", "connect_theme.py", "mxui_tokens.py", "mxui_prefs.py", "mxui_commands.py", "mxui_palette.py", "mxui_dashboard.py", "test_mxui_dashboard.py", "shell_model.py", "shell_view.py", "test_shell_model.py", "phone_update.py", "test_phone_update.py", "window_helper.py", "test_window_helper.py", "dashboard_model.py", "dashboard.py", "test_dashboard.py", "control_policy.py", "glass_art.py", "catalog_table.py", "bounded_io.py", "test_bounded_io.py", "log_tail.py"):
            shutil.copy2(root / file, bundle / file)
        # Máy chủ scrcpy mang tên DroidDesk (engine/build_server.py); thiếu thì dùng bản chính thức trong tools/.
        if (root / "engine" / "scrcpy-server").is_file():
            (bundle / "engine").mkdir(exist_ok=True)
            for file in ("scrcpy-server", "droiddesk-names.patch", "build_server.py", "README.md"):
                shutil.copy2(root / "engine" / file, bundle / "engine" / file)
        subprocess.run([str(bundle / exe.name), "--self-test"], cwd=bundle, check=True, timeout=60)
        (bundle / "THIRD-PARTY.txt").write_text(
            "Unmodified official scrcpy distribution: " + BASE + name + "\n"
            "SHA256: " + expected + "\n"
            "Source and license: https://github.com/Genymobile/scrcpy/tree/" + VERSION + "\n"
            "Original dependency license notices are preserved in tools/.\n"
            "engine/scrcpy-server is that scrcpy v5.0.1 server rebuilt from source with engine/droiddesk-names.patch "
            "(display and virtual input device are named DroidDesk); Apache License 2.0.\n"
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
