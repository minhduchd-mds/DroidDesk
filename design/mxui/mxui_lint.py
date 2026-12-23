#!/usr/bin/env python3
"""Kiểm tra mã giao diện DroidDesk theo chuẩn MXUI (MXUI-STANDARD.md) — phần kiểm được bằng máy (cột "Kiểm" = CODE).

  python3 mxui_lint.py <thư mục nguồn Android workspace> <thư mục pc-connect> [--fix] [--md báo-cáo.md]

--fix chỉ sửa các lỗi cơ học: số đo lệch lưới 4dp, cỡ chữ ngoài thang, bo góc ngoài thang (đưa về giá trị gần nhất).
Màu tự đặt, thiếu nhãn trợ năng… phải sửa tay.
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
T = json.loads((HERE / "mxui.tokens.json").read_text("utf-8"))
TYPE = sorted(T["font"]["size"].values())                       # 12 14 16 18 20 24
RADII = sorted(v for k, v in T["radius"].items() if k != "pill") + [99]   # 8 12 16 20 28 (+pill)
INDICATOR = {0, 1, 2, 3}                                          # nét viền, chấm chỉ báo: được phép ngoài lưới

DESKTOP_FILES = ("DesktopActivity.kt", "DeskPanels.kt", "DeskKit.kt", "AppFrames.kt")
TK_FILES = ("mxui_dashboard.py", "mxui_palette.py", "connect_theme.py")


def nearest(v, scale):
    return min(scale, key=lambda s: (abs(s - v), -s))       # hoà thì lấy giá trị lớn hơn (dễ bấm, dễ đọc hơn)


def grid(v):
    return v if v in INDICATOR or v % 4 == 0 else nearest(v, [v - v % 4, v - v % 4 + 4])


class Finding:
    def __init__(self, rule, path, line, text, fix=None):
        self.rule, self.path, self.line, self.text, self.fix = rule, path, line, text, fix


RX_DP = re.compile(r"\bdp\((\d+)\)")
RX_TEXT = re.compile(r"(textSize\s*=\s*|deskText\([^()]*?,\s*[^,()]*,\s*)(\d+(?:\.\d+)?)f")
RX_RADIUS = [re.compile(p) for p in (
    r"(Ui\.shape\([^()]*?,\s*[^,()]+?,\s*)(\d+)(\))",
    r"(pressable\([^()]*?,\s*[^,()]+?,\s*[^,()]+?,\s*)(\d+)(\b)",
    r"(blueGradient\([^,()]+?,\s*)(\d+)(\))",
    r"(\.body\([^,()]+?,\s*)(\d+)(\))",
    r"(cornerRadius\s*=\s*dp\()(\d+)(\))",
)]
RX_HEX = re.compile(r"\b0x[0-9A-Fa-f]{8}\b")
RX_TK_FONT = re.compile(r"(\(FONT,\s*)(-?)(\d+)")
RX_TK_PAD = re.compile(r"\b(pad[xy]|ipad[xy])=(\(\s*\d+\s*,\s*\d+\s*\)|\d+)")


def lint_kotlin(path, text, findings):
    allow_hex = path.name == "DeskKit.kt"           # màu chỉ được đặt tên trong DeskKit (MX / DeskPalette / GlossIcon)
    for n, line in enumerate(text.splitlines(), 1):
        code = line.split("//")[0]
        for m in RX_DP.finditer(code):
            v = int(m[1])
            if grid(v) != v:
                findings.append(Finding("SPC-01", path, n, f"dp({v}) lệch lưới 4dp → dp({grid(v)})", ("dp", v, grid(v))))
        for m in RX_TEXT.finditer(code):
            v = float(m[2])
            if v not in TYPE:
                findings.append(Finding("TYP-01", path, n, f"cỡ chữ {m[2]} ngoài thang {TYPE} → {nearest(v, TYPE)}", ("text", m[2], nearest(v, TYPE))))
        for rx in RX_RADIUS:
            for m in rx.finditer(code):
                v = int(m[2])
                if v not in RADII and v not in INDICATOR:
                    findings.append(Finding("SHP-01", path, n, f"bo góc {v} ngoài thang {RADII} → {nearest(v, RADII)}", ("radius", m[0], m[1] + str(nearest(v, RADII)) + m[3])))
        if not allow_hex:
            for m in RX_HEX.finditer(code):
                findings.append(Finding("TOK-01", path, n, f"màu tự đặt {m[0]} (dùng DeskPalette / MX)"))
        if "LIGHT_CLOSE" in code and path.name != "DeskKit.kt" or re.search(r"0xFFFF5F57|0xFFFEBC2E|0xFF28C840", code) and path.name != "DeskKit.kt":
            findings.append(Finding("CMP-01", path, n, "thanh tiêu đề tự vẽ: dùng windowChrome()"))


def lint_tk(path, text, findings):
    for n, line in enumerate(text.splitlines(), 1):
        code = line.split("#")[0] if not line.lstrip().startswith(("\"", "'")) else line
        for m in RX_TK_FONT.finditer(code):
            v = int(m[3])
            if v not in TYPE:
                findings.append(Finding("TYP-01", path, n, f"cỡ chữ Tk {m[2]}{v} → {m[2]}{nearest(v, TYPE)}", ("tkfont", m[0], f"{m[1]}{m[2]}{nearest(v, TYPE)}")))
        for m in RX_TK_PAD.finditer(code):
            nums = [int(x) for x in re.findall(r"\d+", m[2])]
            if any(grid(x) != x for x in nums):
                fixed = m[2]
                new = "(" + ",".join(str(grid(x)) for x in nums) + ")" if m[2].startswith("(") else str(grid(nums[0]))
                findings.append(Finding("SPC-01", path, n, f"{m[1]}={m[2]} lệch lưới 4px → {new}", ("tkpad", m[0], f"{m[1]}={new}")))


def check_project(src, findings):
    """PRJ-01: hằng số MX trong DeskKit phải khớp tệp token (một nguồn sự thật)."""
    kit = (src / "DeskKit.kt").read_text("utf-8")
    def const(name):
        m = re.search(r"\b" + name + r"\s*=\s*([0-9.]+)f?\b", kit)
        return float(m[1]) if m else None
    w = T["window"]
    want = {"HEADER_MAC": w["header-mac"], "HEADER_WINDOWS": w["header-windows"], "R_WIN_MAC": w["radius-mac"], "R_WIN_WINDOWS": w["radius-windows"],
            "WIN_BUTTON_W": w["button-windows"], "LIGHT": w["light"], "LIGHT_HIT": w["light-hit"], "R_SMALL": T["radius"]["xs"], "R_CONTROL": T["radius"]["sm"],
            "R_CARD": T["radius"]["md"], "R_DOCK": T["radius"]["xl"], "T_CAPTION": T["font"]["size"]["caption"], "T_BODY": T["font"]["size"]["body"],
            "T_TITLE": T["font"]["size"]["title"], "T_HEADING": T["font"]["size"]["heading"], "T_SECTION": T["font"]["size"]["section"], "T_HERO": T["font"]["size"]["hero"],
            "ICON_S": T["icon"]["s"], "ICON_M": T["icon"]["m"], "ICON_L": T["icon"]["l"]}
    for k, v in want.items():
        got = const(k)
        if got != v:
            findings.append(Finding("PRJ-01", src / "DeskKit.kt", 0, f"MX.{k} = {got}, token = {v}"))
    for k, v in (("BLUE", T["color"]["light"]["brand-hi"]), ("BLUE2", T["color"]["light"]["brand"])):
        m = re.search(r"const val " + k + r" = 0xFF([0-9A-Fa-f]{6})", kit)
        if not m or "#" + m[1].lower() != v:
            findings.append(Finding("PRJ-01", src / "DeskKit.kt", 0, f"DeskPalette.{k} khác token {v}"))
    # Màn hình điện thoại (MxLight.kt) dùng cùng màu sáng
    light = src / "MxLight.kt"
    if light.exists():
        lt = light.read_text("utf-8"); c = T["color"]["light"]
        for k, v in (("INK", c["text"]), ("MUTE", c["muted"]), ("B1", c["brand-hi"]), ("B2", c["brand"]), ("TINT", c["bg2"])):
            m = re.search(r"val " + k + r" = 0xFF([0-9A-Fa-f]{6})", lt)
            if not m or "#" + m[1].lower() != v:
                findings.append(Finding("PRJ-01", light, 0, f"L.{k} khác token {v}"))
    # Mọi cửa sổ dùng chung windowChrome (CMP-01)
    act = (src / "DesktopActivity.kt").read_text("utf-8"); frames = (src / "AppFrames.kt").read_text("utf-8") if (src / "AppFrames.kt").exists() else ""
    if "windowChrome(" not in act or "windowChrome(" not in frames:
        findings.append(Finding("CMP-01", src, 0, "cửa sổ trong Desktop và cửa sổ ứng dụng phải dùng chung windowChrome()"))
    # Định dạng ngày giờ (CNT-02)
    for fmt in ("\"HH:mm\"", "\"dd/MM/yyyy\"", "fun menuDate("):
        if fmt not in act:
            findings.append(Finding("CNT-02", src / "DesktopActivity.kt", 0, f"thiếu định dạng {fmt}"))


def apply_fixes(path, text, items):
    lines = text.splitlines(keepends=True)
    for f in items:
        kind = f.fix[0]; i = f.line - 1; line = lines[i]
        if kind == "dp":
            line = re.sub(r"\bdp\(" + str(f.fix[1]) + r"\)", f"dp({f.fix[2]})", line)
        elif kind == "text":
            v = f.fix[2]; s = (str(int(v)) if float(v).is_integer() else str(v)) + "f"
            line = re.sub(r"(textSize\s*=\s*|deskText\([^()]*?,\s*[^,()]*,\s*)" + re.escape(f.fix[1]) + "f", lambda m: m[1] + s, line)
        else:
            line = line.replace(f.fix[1], f.fix[2])
        lines[i] = line
    return "".join(lines)


def run(src, tk, fix=False):
    findings = []
    for name in DESKTOP_FILES:
        p = src / name
        if p.exists(): lint_kotlin(p, p.read_text("utf-8"), findings)
    for name in TK_FILES:
        p = tk / name
        if p.exists(): (lint_tk(p, p.read_text("utf-8"), findings))
    check_project(src, findings)
    if fix:
        by = {}
        for f in findings:
            if f.fix: by.setdefault(f.path, []).append(f)
        for p, items in by.items():
            p.write_text(apply_fixes(p, p.read_text("utf-8"), items), "utf-8")
        return run(src, tk, False)
    return findings


def report(findings):
    rules = {}
    for f in findings: rules.setdefault(f.rule, []).append(f)
    out = ["| Rule | Số lỗi |", "|---|---|"] + [f"| {r} | {len(v)} |" for r, v in sorted(rules.items())]
    for r, v in sorted(rules.items()):
        out.append(f"\n### {r}")
        out += [f"- {f.path.name}:{f.line} — {f.text}" for f in v[:40]]
        if len(v) > 40: out.append(f"- … và {len(v) - 40} chỗ nữa")
    return "\n".join(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, tk = pathlib.Path(args[0]), pathlib.Path(args[1])
    res = run(src, tk, "--fix" in sys.argv)
    md = report(res)
    if "--md" in sys.argv: pathlib.Path(sys.argv[sys.argv.index("--md") + 1]).write_text(md, "utf-8")
    print(md if res else "MXUI lint: 0 lỗi")
    sys.exit(1 if res else 0)
