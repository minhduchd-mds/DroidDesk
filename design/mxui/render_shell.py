#!/usr/bin/env python3
"""Tạo ảnh cho khung chờ trên máy tính (Section C của Figma) và icon / hình nền cho ứng dụng Android.

  python design/mxui/render_shell.py          (cần Pillow và Microsoft Edge hoặc Chrome; chỉ chạy khi đổi thiết kế)

Tk không vẽ được bóng, bo góc mịn hay SVG, nên các mảnh giao diện được dựng sẵn bằng HTML rồi cắt thành PNG trong suốt.
Nguồn: icon SVG, ảnh lụa, logo, hình minh hoạ trong design/mxui/shell/ lấy từ tệp Figma "DroidDesk".
"""
import pathlib, re, shutil, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "shell"
ROOT = HERE.parents[1]
OUT = ROOT / "pc-connect" / "branding" / "shell"
RES = ROOT / "DroidDesk" / "app" / "src" / "main" / "res"
M = 64                                  # lề chừa cho bóng đổ
DOCK = (("home", "#5b6b85", "#3b4a63"), ("grid", "#2f6fe8", "#1554e6"), ("folder", "#4aa3ff", "#1f6fd6"), ("settings", "#8a94a6", "#5b6b85"))


def svg(name, color, size):
    s = (SRC / "icons" / f"{name}.svg").read_text("utf-8")
    s = re.sub(r'stroke="(#1554E6|white)"', f'stroke="{color}"', s)
    s = re.sub(r'id="clip[^"]*"|clip-path="[^"]*"', "", s)
    return re.sub(r'width="[\d.]+" height="[\d.]+"', f'width="{size}" height="{size}"', s, count=1)


def pieces():
    """tên → (rộng, cao, html). Kích thước gồm cả lề bóng."""
    p = {}
    box = lambda w, h, css, inner="": f'<div style="position:absolute;box-sizing:border-box;left:{M}px;top:{M}px;width:{w}px;height:{h}px;{css}">{inner}</div>'
    flat = lambda w, h, css, inner="": f'<div style="position:absolute;box-sizing:border-box;left:0;top:0;width:{w}px;height:{h}px;{css}">{inner}</div>'
    lights = "".join(f'<i style="position:absolute;left:{9+23*i}px;top:9px;width:14px;height:14px;border-radius:50%;background:{c};box-shadow:inset 0 0 0 .5px #0003"></i>'
                     for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
    p["card"] = (900 + 2 * M, 500 + 2 * M, box(900, 500, "background:#fff;border-radius:10px;box-shadow:0 18px 40px #0d26594d,0 0 0 1px #0000001f",
                 lights + '<b style="position:absolute;left:0;right:0;top:32px;height:1px;background:#0000000f"></b>'))
    icons = "".join(f'<span style="position:absolute;left:{14+52*i}px;top:11px;width:40px;height:40px;border-radius:14px;background:linear-gradient({a},{b});box-shadow:0 3px 8px #0d265929;display:grid;place-items:center">{svg(n, "#fff", 18.5)}</span>'
                    for i, (n, a, b) in enumerate(DOCK))
    p["dock"] = (224 + 2 * M, 62 + 2 * M, box(224, 62, "background:#fffffff2;border:1px solid #ffffff80;border-radius:24px;box-shadow:0 16px 20px #0d265940", icons))
    p["notice"] = (344 + 2 * M, 56 + 2 * M, box(344, 56, "background:#fffffff5;border-radius:16px;box-shadow:0 8px 24px #0d265933,0 0 0 1px #0000001a",
                   f'<span style="position:absolute;left:14px;top:12px;width:32px;height:32px;border-radius:9px;background:linear-gradient(#2f6fe8,#1554e6);display:grid;place-items:center">{svg("grid", "#fff", 18)}</span>'))
    for n in (4, 5):
        lines = "".join(f'<b style="position:absolute;left:0;right:0;top:{41*i}px;height:1px;background:#d3d7de"></b>' for i in range(1, n))
        p[f"steps{n}"] = (848, 41 * n, flat(848, 41 * n, "background:#fafafa;border-radius:10px;overflow:hidden", lines))
    p["device"] = (848, 60, flat(848, 60, "background:#fafafa;border-radius:10px",
                   f'<span style="position:absolute;left:12px;top:10px;width:40px;height:40px;border-radius:10px;background:linear-gradient(#dfe5ee,#b9c3d2);display:grid;place-items:center">{svg("phone", "#fff", 22)}</span>'))
    check = '<svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.4 5 8.8 9.6 3.6" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    for n, c, i in (("todo", "#c2c6cd", ""), ("now", "#1554e6", ""), ("ok", "#22a447", check)):
        p["dot_" + n] = (22, 22, flat(22, 22, f"background:{c};border-radius:50%;display:grid;place-items:center", i))
    for n, bg, dot in (("wait", "#ffe9d1", "#ff8a1f"), ("info", "#dfeaff", "#1554e6"), ("ok", "#dcf5e3", "#22a447"), ("bad", "#fde2e0", "#c4281c")):
        p["pill_" + n] = (200, 26, flat(200, 26, f"background:{bg};border-radius:13px", f'<i style="position:absolute;left:11px;top:9px;width:8px;height:8px;border-radius:50%;background:{dot}"></i>'))
    for n, w, bg in (("btn", 148, "#ebedf0"), ("btn_hover", 148, "#dfe2e7"), ("btn_main", 196, "#1554e6"), ("btn_main_hover", 196, "#2f6fe8")):
        p[n] = (w, 32, flat(w, 32, f"background:{bg};border-radius:8px"))
    p["track"] = (848, 10, flat(848, 10, "background:#e6e8ec;border-radius:5px"))
    p["fill"] = (848, 10, flat(848, 10, "background:#1554e6;border-radius:5px"))
    ink = "#0e1a33"
    p["ic_search"] = (20, 20, flat(20, 20, "", f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>'))
    p["ic_refresh"] = (20, 20, flat(20, 20, "display:grid;place-items:center", svg("refresh", ink, 17)))
    p["ic_settings"] = (20, 20, flat(20, 20, "display:grid;place-items:center", svg("settings", ink, 17)))
    return p


def browser():
    for c in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome"), shutil.which("chromium")):
        if c and pathlib.Path(c).is_file(): return c
    sys.exit("Cần Microsoft Edge hoặc Chrome để dựng ảnh.")


def read_when_done(shot, limit=40):
    """Trên Windows tiến trình khởi động của Edge thoát trước khi tiến trình con ghi xong ảnh."""
    end = time.monotonic() + limit
    while True:
        try:
            with Image.open(shot) as im: return im.convert("RGBA")
        except (OSError, SyntaxError):
            if time.monotonic() > end: sys.exit("Trình duyệt không xuất được ảnh.")
            time.sleep(0.2)


def render():
    OUT.mkdir(parents=True, exist_ok=True)
    y, html, spots = 0, [], {}
    for name, (w, h, inner) in pieces().items():
        html.append(f'<div style="position:absolute;left:0;top:{y}px;width:{w}px;height:{h}px">{inner}</div>')
        spots[name] = (0, y, w, y + h); y += h + 8
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        page = pathlib.Path(d) / "shell.html"; shot = pathlib.Path(d) / "shell.png"
        page.write_text("<!doctype html><meta charset=utf-8><body style='margin:0;background:transparent'>" + "".join(html), "utf-8")
        subprocess.run([browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--default-background-color=00000000",
                        f"--user-data-dir={d}/profile", f"--window-size=1040,{y + 120}", f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=90)
        sheet = read_when_done(shot)
    for name, rect in spots.items(): sheet.crop(rect).save(OUT / f"{name}.png", optimize=True)
    silk = Image.open(SRC / "silk.png").convert("RGB").resize((1920, 1080), Image.LANCZOS)
    silk.save(OUT / "wall.png", optimize=True)
    silk.save(RES / "drawable-nodpi" / "wall_silk.jpg", quality=92)
    logo = Image.open(SRC / "logo.png").convert("RGBA"); logo = logo.crop(logo.getbbox())
    logo.resize((round(logo.width * 52 / logo.height), 52), Image.LANCZOS).save(OUT / "logo.png", optimize=True)
    logo.resize((round(logo.width * 176 / logo.height), 176), Image.LANCZOS).save(RES / "drawable-nodpi" / "logo_wide.png", optimize=True)
    hero = Image.open(SRC / "hero.png").convert("RGBA"); hero.resize((762, round(hero.height * 762 / hero.width)), Image.LANCZOS).save(RES / "drawable-nodpi" / "hero_wide.png", optimize=True)


def vectors():
    """Icon Figma → VectorDrawable (màu đặt bằng tint)."""
    (RES / "drawable").mkdir(exist_ok=True)
    for f in sorted((SRC / "icons").glob("*.svg")):
        root = ET.parse(f).getroot(); box = root.get("viewBox").split()
        paths = [e for e in root.iter("{http://www.w3.org/2000/svg}path")]
        body = "".join(f'\n    <path android:pathData="{e.get("d")}" android:strokeColor="#FFFFFFFF" android:strokeWidth="{float(e.get("stroke-width")):g}" android:strokeLineCap="round" android:strokeLineJoin="round" />' for e in paths)
        (RES / "drawable" / f"ic_{f.stem}.xml").write_text(
            f'<!-- TỰ SINH từ design/mxui/shell/icons/{f.name} (render_shell.py) -->\n<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="{box[2]}" android:viewportHeight="{box[3]}">{body}\n</vector>\n', "utf-8")


if __name__ == "__main__":
    vectors(); render()
    print("Đã tạo", len(list(OUT.glob("*.png"))), "ảnh trong", OUT)
