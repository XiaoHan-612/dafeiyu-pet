#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面宠物 v3.0 - DeepSeek大肥鱼
16种中文表情 | 拖拽稳定 | 随机表情间隔可调
"""

import os
import sys
import json
import random
import time
import tkinter as tk
from tkinter import Menu
from PIL import Image, ImageTk, ImageSequence
import threading

try:
    import pystray
    HAS_PYSTRAY = True
except ImportError:
    HAS_PYSTRAY = False


def get_base_path():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def res(relative):
    return os.path.join(get_base_path(), relative)


# ═══════════════════════════════════════════════════
#  表情定义（中文名称）
# ═══════════════════════════════════════════════════

EXPRESSIONS = {
    "cheerful": "开心",
    "angry": "生气",
    "sleepy": "困倦",
    "thinking": "思考",
    "crying": "哭泣",
    "shocked": "震惊",
    "desk-facepalm": "捂脸",
    "relaxed": "放松",
    "proud": "骄傲",
    "skeptical": "怀疑",
    "deepseek-pressure": "压力",
    "apologetic": "道歉",
    "desk-confused": "困惑",
    "desk-done": "完成",
    "desk-coding": "编码",
    "deepseek-rice": "吃饭",
}


# ═══════════════════════════════════════════════════
#  GIF 动画加载器
# ═══════════════════════════════════════════════════

class GifAnimation:
    """GIF 动画 - 实时处理棋盘格透明度"""

    CHECKER_1 = (238, 237, 237)
    CHECKER_2 = (202, 201, 202)

    def __init__(self, gif_path, size=(200, 200)):
        self.frames = []
        self.durations = []
        self.idx = 0
        try:
            gif = Image.open(res(gif_path))
            for frame in ImageSequence.Iterator(gif):
                frame = frame.convert("RGBA")
                pixels = list(frame.getdata())

                new_pixels = []
                for r, g, b, a in pixels:
                    dist1 = abs(r - self.CHECKER_1[0]) + abs(g - self.CHECKER_1[1]) + abs(b - self.CHECKER_1[2])
                    dist2 = abs(r - self.CHECKER_2[0]) + abs(g - self.CHECKER_2[1]) + abs(b - self.CHECKER_2[2])

                    if dist1 < 25 or dist2 < 25:
                        new_pixels.append((r, g, b, 0))
                    else:
                        new_pixels.append((r, g, b, 255))

                frame.putdata(new_pixels)
                frame = frame.resize(size, Image.Resampling.LANCZOS)
                self.frames.append(ImageTk.PhotoImage(frame))
                duration = frame.info.get("duration", 100) if hasattr(frame, 'info') else 100
                self.durations.append(max(duration, 50))
        except Exception as e:
            print(f"[GIF 加载失败] {gif_path}: {e}")

    def current(self):
        return self.frames[self.idx % len(self.frames)] if self.frames else None

    def current_duration(self):
        return self.durations[self.idx % len(self.durations)] if self.durations else 100

    def advance(self):
        if self.frames:
            self.idx = (self.idx + 1) % len(self.frames)


# ═══════════════════════════════════════════════════
#  设置管理
# ═══════════════════════════════════════════════════

class Settings:
    DEFAULTS = {
        "window_x": None,
        "window_y": None,
        "pet_size": 1.0,
        "random_expression": True,
        "expression_interval": 30,  # 随机表情间隔（秒）
        "auto_move": True,
    }

    def __init__(self):
        self.path = os.path.join(get_base_path(), "config.json")
        self.data = self._load()

    def _load(self):
        try:
            if os.path.exists(self.path):
                with open(self.path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return dict(self.DEFAULTS)

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get(self, k, d=None):
        return self.data.get(k, d)

    def set(self, k, v):
        self.data[k] = v
        self.save()


# ═══════════════════════════════════════════════════
#  右键菜单
# ═══════════════════════════════════════════════════

class PetMenu:
    def __init__(self, pet):
        self.pet = pet
        self.menu = Menu(pet.root, tearoff=False)

        # 表情子菜单
        self.expr_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="😊 选择表情", menu=self.expr_menu)
        for key, name in EXPRESSIONS.items():
            self.expr_menu.add_command(
                label=name,
                command=lambda k=key: pet.show_expression_by_key(k)
            )

        self.menu.add_separator()

        # 大小调节
        size_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="📐 大小", menu=size_menu)
        size_menu.add_command(label="放大", command=lambda: pet.resize(1.2))
        size_menu.add_command(label="缩小", command=lambda: pet.resize(0.8))
        size_menu.add_command(label="还原", command=lambda: pet.resize(1.0 / pet.scale))

        # 间隔时间调节
        interval_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="⏱️ 表情间隔", menu=interval_menu)
        for secs in [10, 20, 30, 60, 120]:
            interval_menu.add_command(
                label=f"{secs}秒",
                command=lambda s=secs: pet.set_expression_interval(s)
            )

        self.menu.add_separator()

        # 设置
        self._random_var = tk.BooleanVar(value=pet.cfg.get("random_expression", True))
        self.menu.add_checkbutton(label="🎲 随机表情", variable=self._random_var,
                                  command=pet.toggle_random_expression)

        self._move_var = tk.BooleanVar(value=pet.cfg.get("auto_move", True))
        self.menu.add_checkbutton(label="🚶 自动移动", variable=self._move_var,
                                  command=pet.toggle_auto_move)

        self.menu.add_separator()
        self.menu.add_command(label="❌ 退出", command=pet._quit)

    def popup(self, event):
        self.menu.post(event.x_root, event.y_root)


# ═══════════════════════════════════════════════════
#  桌面宠物主类
# ═══════════════════════════════════════════════════

class DesktopPet:
    BASE_SIZE = 200
    CLICK_COOLDOWN = 1000

    def __init__(self):
        self.cfg = Settings()
        self.scale = self.cfg.get("pet_size", 1.0)
        self._drag = {"sx": 0, "sy": 0, "on": False}
        self._cache = {}
        self._tick_job = None
        self._last_click_time = 0
        self._last_activity_time = time.time()
        self._current_expression = None
        self._expression_end_time = 0
        self._is_dragging = False  # 标记是否正在拖拽

        # ── 窗口 ──
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        sz = self._sz()
        # 使用黑色背景，GIF本身有透明通道
        self.canvas = tk.Canvas(
            self.root, width=sz, height=sz, bg="black", highlightthickness=0
        )
        self.canvas.pack()

        # 位置
        sx = self.cfg.get("window_x")
        sy = self.cfg.get("window_y")
        if sx is None or sy is None:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            sx, sy = sw - sz - 60, sh - sz - 120
        self.root.geometry(f"{sz}x{sz}+{sx}+{sy}")

        # 事件
        self.canvas.bind("<Button-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<Button-3>", self._menu_popup)
        self.canvas.bind("<Double-Button-1>", self._double_click)
        self.canvas.bind("<Enter>", self._on_enter)
        self.root.protocol("WM_DELETE_WINDOW", self._quit)

        # 快捷键
        self.root.bind("<Control-Shift-H>", lambda e: self._toggle_visibility())

        # 菜单
        self._pet_menu = PetMenu(self)

        # 托盘
        self._tray = None
        if HAS_PYSTRAY:
            self._start_tray()

        # 启动
        self.root.deiconify()
        self._show_idle()
        self._tick()
        self._schedule_move()
        self._schedule_random_expression()
        self._schedule_sleep_check()
        self.root.mainloop()

    def _sz(self):
        return int(self.BASE_SIZE * self.scale)

    # ── 资源加载 ──

    def _load_expression(self, key, size):
        """加载表情图片"""
        cache_key = (f"expr_{key}", size)
        if cache_key in self._cache:
            return self._cache[cache_key]

        path = f"assets/deepseek_whale/expressions/{key}.png"
        full_path = res(path)
        if not os.path.exists(full_path):
            return None

        try:
            img = Image.open(full_path).convert("RGBA")
            img = img.resize(size, Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._cache[cache_key] = photo
            return photo
        except Exception as e:
            print(f"[表情加载失败] {key}: {e}")
            return None

    def _load_idle(self, size):
        """加载待机动画"""
        cache_key = ("idle", size)
        if cache_key in self._cache:
            return self._cache[cache_key]

        path = "assets/deepseek_whale/idle.gif"
        try:
            anim = GifAnimation(path, size)
            self._cache[cache_key] = anim
            return anim
        except Exception as e:
            print(f"[待机动画加载失败] {e}")
            return None

    # ── 显示 ──

    def _show_expression(self, key):
        """显示表情"""
        sz = (self._sz(), self._sz())
        photo = self._load_expression(key, sz)
        if photo:
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=photo, tags="pet")

    def _show_idle(self):
        """显示待机动画"""
        sz = (self._sz(), self._sz())
        anim = self._load_idle(sz)
        if anim and anim.current():
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=anim.current(), tags="pet")

    def _tick(self):
        """动画刷新"""
        # 如果正在拖拽，不更新动画
        if self._is_dragging:
            self._tick_job = self.root.after(100, self._tick)
            return

        # 如果有表情且未过期，显示表情
        if self._current_expression and time.time() < self._expression_end_time:
            self._show_expression(self._current_expression)
        else:
            # 清除过期表情
            self._current_expression = None

            # 显示待机动画
            sz = (self._sz(), self._sz())
            anim = self._load_idle(sz)
            if anim and anim.current():
                anim.advance()
                f = anim.current()
                if f:
                    self.canvas.delete("pet")
                    self.canvas.create_image(0, 0, anchor=tk.NW, image=f, tags="pet")

        self._tick_job = self.root.after(100, self._tick)

    # ── 表情控制 ──

    def show_expression_by_key(self, key, duration=3.0):
        """通过key显示表情"""
        self._current_expression = key
        self._expression_end_time = time.time() + duration
        self._show_expression(key)

    def _schedule_random_expression(self):
        """随机表情调度"""
        if self.cfg.get("random_expression", True) and not self._is_dragging:
            if random.random() < 0.3:
                key = random.choice(list(EXPRESSIONS.keys()))
                self.show_expression_by_key(key, duration=2.0)

        interval = self.cfg.get("expression_interval", 30) * 1000
        self.root.after(interval, self._schedule_random_expression)

    def set_expression_interval(self, seconds):
        """设置随机表情间隔"""
        self.cfg.set("expression_interval", seconds)

    def toggle_random_expression(self):
        """切换随机表情"""
        current = self.cfg.get("random_expression", True)
        self.cfg.set("random_expression", not current)

    # ── 睡眠检测 ──

    def _schedule_sleep_check(self):
        idle_time = time.time() - self._last_activity_time
        if idle_time > 300 and not self._current_expression:
            self.show_expression_by_key("sleepy", duration=10)
        self.root.after(10000, self._schedule_sleep_check)

    # ── 鼠标交互 ──

    def _press(self, e):
        self._last_activity_time = time.time()
        self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root
        self._drag["on"] = False
        self._is_dragging = False

        # 点击反应
        now = time.time() * 1000
        if now - self._last_click_time > self.CLICK_COOLDOWN:
            self._last_click_time = now
            expr = random.choice(["shocked", "angry", "cheerful", "desk-facepalm"])
            self.show_expression_by_key(expr, duration=1.5)

    def _double_click(self, e):
        self.show_expression_by_key("cheerful", duration=2.0)

    def _on_enter(self, e):
        if not self._current_expression and not self._is_dragging:
            self.show_expression_by_key("cheerful", duration=1.0)

    def _drag_move(self, e):
        self._last_activity_time = time.time()
        dx = e.x_root - self._drag["sx"]
        dy = e.y_root - self._drag["sy"]

        if not self._drag["on"] and (abs(dx) > 3 or abs(dy) > 3):
            self._drag["on"] = True
            self._is_dragging = True
            # 拖拽时固定显示震惊表情
            self._current_expression = "shocked"
            self._expression_end_time = time.time() + 999  # 长时间显示
            self._show_expression("shocked")

        if self._drag["on"]:
            x = self.root.winfo_x() + dx
            y = self.root.winfo_y() + dy
            self.root.geometry(f"+{x}+{y}")
            self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root

    def _release(self, e):
        self._last_activity_time = time.time()
        self.cfg.set("window_x", self.root.winfo_x())
        self.cfg.set("window_y", self.root.winfo_y())

        if self._drag["on"]:
            # 拖拽结束，显示放松表情
            self.show_expression_by_key("relaxed", duration=2.0)

        self._drag["on"] = False
        self._is_dragging = False

    def _menu_popup(self, event):
        self._pet_menu.popup(event)

    # ── 缩放 ──

    def resize(self, factor):
        self.scale = round(max(0.3, min(self.scale * factor, 3.0)), 2)
        self.cfg.set("pet_size", self.scale)
        self._cache.clear()
        sz = self._sz()
        self.root.geometry(f"{sz}x{sz}")
        self.canvas.config(width=sz, height=sz)
        if self._current_expression:
            self._show_expression(self._current_expression)
        else:
            self._show_idle()

    def toggle_auto_move(self):
        current = self.cfg.get("auto_move", True)
        self.cfg.set("auto_move", not current)

    def _toggle_visibility(self):
        if self.root.winfo_viewable():
            self.root.withdraw()
        else:
            self.root.deiconify()

    # ── 自动移动 ──

    def _schedule_move(self):
        self.root.after(random.randint(3000, 6000), self._do_move)

    def _do_move(self):
        if not self.cfg.get("auto_move", True) or self._is_dragging:
            self._schedule_move()
            return

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        sz = self._sz()
        dx = random.choice([-30, -20, -10, 10, 20, 30])
        dy = random.randint(-10, 10)
        x = max(0, min(self.root.winfo_x() + dx, sw - sz))
        y = max(0, min(self.root.winfo_y() + dy, sh - sz))
        self.root.geometry(f"+{x}+{y}")
        self.cfg.set("window_x", x)
        self.cfg.set("window_y", y)
        self._schedule_move()

    # ── 托盘 ──

    def _start_tray(self):
        try:
            menu = pystray.Menu(
                pystray.MenuItem("显示/隐藏", lambda i, q: self._toggle_visibility(), default=True),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("退出", lambda i, q: self.root.after(0, self._quit)),
            )
            icon = Image.new("RGB", (64, 64), (30, 100, 200))
            self._tray = pystray.Icon("大肥鱼桌宠", icon, "大肥鱼桌宠", menu)
            threading.Thread(target=self._tray.run, daemon=True).start()
        except Exception as e:
            print(f"[托盘] {e}")

    # ── 退出 ──

    def _quit(self):
        self.cfg.save()
        if self._tick_job:
            self.root.after_cancel(self._tick_job)
        if self._tray:
            try:
                self._tray.stop()
            except Exception:
                pass
        self.root.quit()
        self.root.destroy()


if __name__ == "__main__":
    DesktopPet()
