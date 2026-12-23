"""Vẽ khung chờ Desktop C bằng Tk Canvas: hình nền, thanh trên, Dock và cửa sổ kết nối.

Cùng một giao diện trên Windows và macOS. Nội dung lấy từ shell_model.Shell; hành động gọi qua `act(tên)`.
Ảnh trong branding/shell do design/mxui/render_shell.py tạo.
"""
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from connect_theme import FONT, FG, MUTED, BLUE

ART = Path(__file__).resolve().parent / "branding" / "shell"
CARD_W, CARD_H, SHADOW, INNER = 900, 500, 64, 26
WIDE = CARD_W - 2 * INNER                       # bề rộng nội dung trong cửa sổ kết nối
DOCK = (("home", "Desktop"), ("apps", "Ứng dụng"), ("files", "Tệp tin"), ("settings", "Cài đặt"))
DAYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
TONES = {"wait": "#8a3d00", "info": "#1554e6", "ok": "#1f7a3a", "bad": "#b3261e"}


def clock_text(t=None):
    t = t or time.localtime()
    return f"{DAYS[t.tm_wday]} {t.tm_mday} thg {t.tm_mon}   {t.tm_hour:02d}:{t.tm_min:02d}"


class ShellView:
    def __init__(self, host, act, menus):
        self.host, self.act, self.menus = host, act, menus
        self.art, self.shell, self.drawn, self.targets, self.ring = {}, None, None, [], -1
        self.size = (0, 0); self.note_until = 0; self.phase_x = 0.0
        self.canvas = c = tk.Canvas(host, highlightthickness=0, bd=0, bg="#eef2fd", takefocus=1)
        c.pack(fill="both", expand=True)
        host.devices = ttk.Combobox(c, textvariable=host.serial, state="readonly", width=44)
        host.devices.bind("<<ComboboxSelected>>", lambda e: host.device_changed())
        c.bind("<Configure>", lambda e: self.layout(e.width, e.height))
        for seq, step in (("<Tab>", 1), ("<Shift-Tab>", -1)): c.bind(seq, lambda e, s=step: self.move_ring(s))
        for seq in ("<Return>", "<space>"): c.bind(seq, lambda e: self.press_ring())
        c.focus_set()

    def image(self, name):
        if name not in self.art: self.art[name] = tk.PhotoImage(master=self.host, file=str(ART / f"{name}.png"))
        return self.art[name]

    def text(self, x, y, value, size=14, color=FG, bold=False, anchor="w", tag="live", **kw):
        font = (FONT, -size, "bold") if bold else (FONT, -size)
        return self.canvas.create_text(x, y, text=value, font=font, fill=color, anchor=anchor, tags=(tag,), **kw)

    # --- vùng bấm được: chuột, con trỏ, phím Tab / Enter ---
    def hot(self, name, box, action, tag="live", hover=None):
        c = self.canvas;
        area = c.create_rectangle(*box, outline="", fill="", tags=(tag,))
        def over(on):
            c.configure(cursor="hand2" if on else "")
            if hover: hover(on)
        c.tag_bind(area, "<Button-1>", lambda e: action())
        c.tag_bind(area, "<Enter>", lambda e: over(True)); c.tag_bind(area, "<Leave>", lambda e: over(False))
        self.targets.append((tag, name, box, action))

    def move_ring(self, step):
        if not self.targets: return "break"
        self.ring = (self.ring + step) % len(self.targets); self.draw_ring(); return "break"

    def press_ring(self):
        if 0 <= self.ring < len(self.targets): self.targets[self.ring][3]()
        elif self.shell and (self.shell.main or self.shell.second): self.act((self.shell.main or self.shell.second)[1])
        return "break"

    def draw_ring(self):
        c = self.canvas; c.delete("ring")
        if 0 <= self.ring < len(self.targets):
            x0, y0, x1, y1 = self.targets[self.ring][2]
            c.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3, outline=BLUE, width=2, tags="ring")

    # --- phần cố định ---
    def layout(self, w, h):
        if (w, h) == self.size or w < 2: return
        self.size = (w, h); c = self.canvas; c.delete("all"); self.targets = []; self.ring = -1; self.drawn = None
        wall = self.image("wall")
        if w > wall.width() or h > wall.height():
            if "wall2" not in self.art: self.art["wall2"] = wall.zoom(2)
            wall = self.art["wall2"]
        c.create_image(w // 2, h // 2, image=wall, tags="base")
        x = 22
        for i, (label, build) in enumerate(self.menus):
            item = self.text(x, 22, label, 14, bold=i == 0, tag="base"); x0, _, x1, _ = c.bbox(item)
            self.hot(label, (x0 - 8, 6, x1 + 8, 38), lambda b=build, px=x0 - 8: self.popup(b, px), tag="base"); x = x1 + 20
        self.clock = self.text(w - 20, 22, clock_text(), 14, bold=True, anchor="e", tag="base")
        right = c.bbox(self.clock)[0] - 22
        for name, icon in (("settings", "ic_settings"), ("palette", "ic_search"), ("refresh", "ic_refresh")):
            c.create_image(right, 22, image=self.image(icon), tags="base")
            self.hot(name, (right - 14, 8, right + 14, 36), lambda n=name: self.act(n), tag="base"); right -= 34
        dock_y = h - 16 - 31
        c.create_image(w // 2, dock_y, image=self.image("dock"), tags="base")
        for i, (name, _) in enumerate(DOCK):
            left = w // 2 - 112 + 14 + 52 * i
            self.hot(name, (left, dock_y - 20, left + 40, dock_y + 20), lambda n=name: self.act(n), tag="base", hover=lambda on, i=i, y=dock_y: self.tip(on, i, y))
        self.top = max(52, min((h - CARD_H) // 2, dock_y - 31 - 16 - CARD_H)); self.left = (w - CARD_W) // 2
        c.create_image(w // 2, self.top + CARD_H // 2, image=self.image("card"), tags="base")
        self.text(self.left + 92, self.top + 16, "DroidDesk", 14, bold=True, tag="base")
        for i, name in enumerate(("close", "minimize", "zoom")):
            self.hot(name, (self.left + 7 + 23 * i, self.top + 7, self.left + 25 + 23 * i, self.top + 25), lambda n=name: self.act(n), tag="base")
        c.create_image(self.left + INNER, self.top + 46, image=self.image("logo"), anchor="nw", tags="base")
        if self.shell: self.show(self.shell)

    def tip(self, on, i, y):
        c = self.canvas; c.delete("tip")
        if not on: return
        item = self.text(self.size[0] // 2 - 112 + 34 + 52 * i, y - 46, DOCK[i][1], 12, anchor="center", tag="tip")
        x0, y0, x1, y1 = c.bbox(item); c.create_rectangle(x0 - 8, y0 - 4, x1 + 8, y1 + 4, fill="#ffffff", outline="#d9e0ea", tags="tip"); c.tag_raise(item)

    def popup(self, build, x):
        menu = build(); c = self.canvas
        try: menu.tk_popup(c.winfo_rootx() + x, c.winfo_rooty() + 40)
        finally: menu.grab_release()

    # --- phần thay đổi theo trạng thái ---
    def show(self, shell):
        self.shell = shell
        if self.size == (0, 0) or self.drawn == shell: return
        self.drawn = shell; c = self.canvas
        for tag in ("live", "bar", "ring"): c.delete(tag)
        self.targets = [t for t in self.targets if t[0] != "live"]; self.ring = -1
        x, y = self.left + INNER, self.top + 46
        pill = x + WIDE - 200
        c.create_image(pill, y + 13, image=self.image("pill_" + shell.tone), anchor="nw", tags="live")
        self.text(pill + 106, y + 26, shell.badge, 12, TONES[shell.tone], True, "center")
        y += 72
        if shell.device:
            c.create_image(x, y, image=self.image("device"), anchor="nw", tags="live")
            name, _, sub = shell.device.partition("\n")
            self.text(x + 64, y + (20 if sub else 30), name, 14, bold=True)
            if sub: self.text(x + 64, y + 40, sub, 12, MUTED)
            y += 76
        self.text(x, y + 8, shell.title, 16, bold=True); y += 28
        if shell.steps:
            c.create_image(x, y, image=self.image(f"steps{len(shell.steps)}"), anchor="nw", tags="live")
            for i, (mark, label) in enumerate(shell.steps):
                cy = y + 41 * i + 20
                c.create_image(x + 23, cy, image=self.image("dot_" + mark), tags="live")
                if mark != "ok": self.text(x + 23, cy, str(i + 1), 12, "#ffffff" if mark == "now" else "#3b4a63", True, "center")
                self.text(x + 46, cy, label, 14, FG if mark == "now" else MUTED, mark == "now")
            y += 41 * len(shell.steps) + 16
        if shell.choose: c.create_window(x, y, window=self.host.devices, anchor="nw", width=420, height=32, tags="live"); y += 48
        if shell.caption:
            item = self.text(x, y, shell.caption, 14, bold=bool(shell.steps), anchor="nw", width=WIDE); y = c.bbox(item)[3] + 8
        button_y = y
        if shell.progress is not None:
            self.bar = (x, y, WIDE - (148 + 12 if shell.second and not shell.main else 0)); button_y = y - 11
            c.create_image(x, y, image=self.slice("track", self.bar[2]), anchor="nw", tags="live"); self.draw_bar(); y += 18
        if shell.hint:
            item = self.text(x, y, shell.hint, 12, MUTED, anchor="nw", width=WIDE - 170); y = c.bbox(item)[3] + 12
        if shell.main:
            self.button(shell.main, x, y, True)
            if shell.second: self.button(shell.second, x + 196 + 12, y, False)
        elif shell.second: self.button(shell.second, x + WIDE - 148, button_y if shell.progress is not None else y, False)

    def button(self, spec, x, y, main):
        label, action = spec; base = "btn_main" if main else "btn"; w = 196 if main else 148
        face = self.canvas.create_image(x, y, image=self.image(base), anchor="nw", tags="live"); self.image(base + "_hover")
        self.text(x + w // 2, y + 16, label, 14, "#ffffff" if main else FG, main, "center")
        self.hot(label, (x, y, x + w, y + 32), lambda: self.act(action), hover=lambda on: self.canvas.itemconfigure(face, image=self.art[base + ("_hover" if on else "")]))

    def slice(self, name, width):
        """Cắt một đoạn ảnh thanh tiến trình, giữ hai đầu bo tròn."""
        width = max(int(width), 10); full = self.image(name); key = (name, width)
        if key not in self.art:
            img = tk.PhotoImage(master=self.host, width=width, height=10)
            self.host.tk.call(img, "copy", full, "-from", 0, 0, width - 5, 10, "-to", 0, 0)
            self.host.tk.call(img, "copy", full, "-from", full.width() - 5, 0, full.width(), 10, "-to", width - 5, 0)
            self.art[key] = img
        return self.art[key]

    def draw_bar(self):
        x, y, w = self.bar; p = self.shell.progress; self.canvas.delete("bar")
        if p == "wait": left, part = x + (w - w // 4) * self.phase_x, w // 4
        else: left, part = x, max(10, round(w * max(0, min(p, 1))))
        self.canvas.create_image(left, y, image=self.slice("fill", part), anchor="nw", tags="bar")

    def animate(self, now):
        """Gọi đều đặn khi khung chờ đang hiện: thanh dò chạy qua lại, đồng hồ, thông báo tự ẩn."""
        if self.size == (0, 0): return
        if self.shell and self.shell.progress == "wait" and self.drawn == self.shell:
            t = (now % 3.2) / 1.6; t = t if t <= 1 else 2 - t; self.phase_x = t * t * (3 - 2 * t); self.draw_bar()
        self.canvas.itemconfigure(self.clock, text=clock_text())
        if self.note_until and now > self.note_until: self.note_until = 0; self.canvas.delete("note")

    def notify(self, text, now, seconds=6):
        if self.size == (0, 0) or not text: return
        c = self.canvas; c.delete("note"); x = self.size[0] - 12 - 344
        c.create_image(x - SHADOW, 48 - SHADOW, image=self.image("notice"), anchor="nw", tags="note")
        self.text(x + 58, 64, "DroidDesk", 14, bold=True, tag="note")
        self.text(x + 58, 84, text if len(text) <= 44 else text[:43] + "…", 12, MUTED, tag="note")
        self.note_until = now + seconds
