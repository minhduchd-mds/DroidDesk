"""Conservative package-wide stop policy. Read-only inspection is broader than stopping."""
import re
PKG=re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
# Initial audited scope: common media apps. System-installed copies are still denied.
MEDIA_PACKAGES=frozenset(("com.zhiliaoapp.musically","com.ss.android.ugc.trill","com.ss.android.ugc.aweme",
    "com.google.android.youtube","com.spotify.music","com.netflix.mediaclient","org.videolan.vlc",
    "com.soundcloud.android","com.mxtech.videoplayer.ad","com.mxtech.videoplayer.pro"))
def eligible_package(pkg):
    return isinstance(pkg,str) and bool(PKG.fullmatch(pkg)) and pkg in MEDIA_PACKAGES
def package_set(output):
    return {s[8:].strip() for s in output.splitlines() if s.startswith("package:") and PKG.fullmatch(s[8:].strip())}
def stop_guard(run,adb,serial,pkg):
    if not eligible_package(pkg):raise ValueError("App không nằm trong phạm vi dừng an toàn.")
    def shell(*args):return run([adb,"-s",serial,"shell",*args],timeout=12)
    if run([adb,"-s",serial,"get-state"],timeout=5).strip()!="device":raise ValueError("Thiết bị chưa kết nối.")
    if shell("am","get-current-user").strip()!="0":raise ValueError("Chỉ hỗ trợ người dùng Android chính (0).")
    third=package_set(shell("pm","list","packages","-3","--user","0"))
    system=package_set(shell("pm","list","packages","-s","--user","0"))
    if not third or not system or pkg not in third or pkg in system:raise ValueError("Ứng dụng hệ thống hoặc chưa xác minh được phân loại.")
    home=shell("cmd","package","resolve-activity","--brief","--user","0","-a","android.intent.action.MAIN","-c","android.intent.category.HOME")
    if not re.search(r"(?m)^\s*[A-Za-z0-9_.]+/[A-Za-z0-9_.$]+\s*$",home):raise ValueError("Không xác minh được launcher.")
    if pkg+"/" in home:raise ValueError("Launcher được bảo vệ.")
    for name in ("enabled_input_methods","enabled_accessibility_services","enabled_notification_listeners","always_on_vpn_app"):
        value=shell("settings","--user","0","get","secure",name).strip()
        if not value or "Error" in value or "Exception" in value:raise ValueError("Không xác minh được dịch vụ bảo vệ.")
        if re.search(r"(?<![A-Za-z0-9_.])"+re.escape(pkg)+r"(?![A-Za-z0-9_.])",value):raise ValueError("Ứng dụng đang cung cấp dịch vụ được bảo vệ.")
    admin=shell("dumpsys","device_policy")
    if not admin.strip() or re.search(r"permission denial|not found|can't find",admin,re.I):raise ValueError("Không xác minh được quản trị thiết bị.")
    if pkg in admin:raise ValueError("Ứng dụng quản trị được bảo vệ.")
    info=shell("dumpsys","package",pkg)
    if "Package ["+pkg+"]" not in info or re.search(r"\b(?:SYSTEM|PERSISTENT|UPDATED_SYSTEM_APP)\b|BIND_(?:VPN_SERVICE|DEVICE_ADMIN|ACCESSIBILITY_SERVICE|INPUT_METHOD)",info):raise ValueError("Ứng dụng hoặc dịch vụ được bảo vệ.")
    return True
