"""Build lại máy chủ scrcpy 5.0.1 (phần chạy trên điện thoại) mang tên "DroidDesk" thay cho "scrcpy".

Điện thoại hiện tên màn hình ảo (và tên chuột / bàn phím ảo) mà máy chủ scrcpy đặt; bản chính thức đặt cứng là
"scrcpy". droiddesk-names.patch chỉ đổi các tên đó. Giao thức, kênh kết nối và số phiên bản giữ nguyên, nên máy
chủ này vẫn khớp DroidDesk-Engine.exe (scrcpy 5.0.1 chính thức, không sửa).

Làm đúng các bước của server/build_without_gradle.sh trong mã scrcpy, nhưng chạy được cả trên Windows
(đường dẫn và dấu ngăn classpath khác Linux / macOS).

Cần: git, JDK 17 (javac), Android SDK có platform 36 và build-tools 36.0.0.
Chạy:  python build_server.py --sdk <thư mục Android SDK>
Kết quả: scrcpy-server cạnh tệp này; giấy phép Apache 2.0 của scrcpy, ghi chú thay đổi ở THIRD-PARTY.txt.
"""
import argparse
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "5.0.1"
HERE = Path(__file__).resolve().parent


def tool(build_tools, name):
    for suffix in (".exe", ".bat", ""):
        p = build_tools / (name + suffix)
        if p.is_file():
            return str(p)
    raise SystemExit(f"Không thấy {name} trong {build_tools}")


def run(cmd, cwd):
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def build(sdk, platform="36", build_tools="36.0.0", src=None):
    work = Path(tempfile.mkdtemp(prefix="droiddesk-server-"))
    repo = Path(src) if src else work / "scrcpy"
    if not src:
        run(["git", "clone", "-q", "--depth", "1", "--branch", "v" + VERSION, "https://github.com/Genymobile/scrcpy.git", repo], work)
        run(["git", "apply", HERE / "droiddesk-names.patch"], repo)
    plat = Path(sdk) / "platforms" / ("android-" + platform)
    bt = Path(sdk) / "build-tools" / build_tools
    android_jar, framework_aidl, lambda_jar = plat / "android.jar", plat / "framework.aidl", bt / "core-lambda-stubs.jar"
    gen, classes = work / "gen", work / "classes"
    (gen / "com/genymobile/scrcpy").mkdir(parents=True)
    classes.mkdir()
    (gen / "com/genymobile/scrcpy/BuildConfig.java").write_text(
        "package com.genymobile.scrcpy;\n\npublic final class BuildConfig {\n"
        "  public static final boolean DEBUG = false;\n"
        f'  public static final String VERSION_NAME = "{VERSION}";\n}}\n', "utf-8")

    # aidl.exe trên Windows chỉ nhận đường dẫn tuyệt đối dùng dấu "\" (cả -I lẫn tệp); os.path.normpath lo việc đó.
    aidl_dir = Path(os.path.normpath(repo / "server/src/main/aidl"))
    aidl = tool(bt, "aidl")
    for name, extra in (("android/content/IOnPrimaryClipChangedListener.aidl", []), ("android/view/IDisplayWindowListener.aidl", ["-p", framework_aidl])):
        run([aidl, "-o" + os.path.normpath(gen), "-I" + str(aidl_dir), *extra, os.path.normpath(aidl_dir / name)], aidl_dir)

    java = repo / "server/src/main/java"
    fake = sorted(glob.glob("android/content/*.java", root_dir=java))
    pkgs = ("", "audio", "control", "device", "display", "model", "opengl", "util", "video", "wrappers")
    sources = [f for p in pkgs for f in sorted(glob.glob(f"com/genymobile/scrcpy/{p + '/' if p else ''}*.java", root_dir=java))]
    javac = Path(os.environ["JAVA_HOME"]) / "bin" / "javac" if os.environ.get("JAVA_HOME") else "javac"
    run([javac, "-encoding", "UTF-8", "-bootclasspath", android_jar, "-cp", os.pathsep.join([str(lambda_jar), str(gen)]),
         "-d", classes, "-source", "1.8", "-target", "1.8", "-nowarn", *fake, *sources], java)

    # Mọi tệp .class của từng gói, gồm cả lớp con (Foo$Bar.class), như mẫu *.class trong script gốc.
    folders = ["android/view", "android/content"] + [f"com/genymobile/scrcpy{'/' + p if p else ''}" for p in pkgs]
    compiled = [c for f in folders for c in sorted(glob.glob(f + "/*.class", root_dir=classes))]
    run([tool(bt, "d8"), "--classpath", android_jar, "--output", work / "classes.zip", *compiled], classes)
    out = HERE / "scrcpy-server"
    shutil.copyfile(work / "classes.zip", out)
    shutil.rmtree(work, ignore_errors=True)
    print(out, hashlib.sha256(out.read_bytes()).hexdigest())
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--sdk", default=os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"), required=False)
    a.add_argument("--src", help="mã scrcpy v5.0.1 đã áp droiddesk-names.patch (bỏ qua bước tải)")
    args = a.parse_args()
    if not args.sdk:
        sys.exit("Cần --sdk hoặc biến ANDROID_HOME")
    build(args.sdk, src=args.src)
