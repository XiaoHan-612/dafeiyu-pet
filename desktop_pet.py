#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面宠物 v2.0 - DeepSeek大肥鱼 & 蓝发女仆
支持16种表情 | 多种交互方式 | 快捷键 | 随机表情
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
from enum import Enum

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
#  状态定义
# ═══════════════════════════════════════════════════

class PetState(Enum):
    IDLE = "idle"
    WALKING = "walking"
    CLICKED = "clicked"
    DRAGGING = "dragging"
    HOVER = "hover"
    SLEEPING = "sleeping"


# ═══════════════════════════════════════════════════
#  表情定义
# ═══════════════════════════════════════════════════

class Expression(Enum):
    CHEERFUL = "cheerful"        # 开心
    ANGRY = "angry"              # 生气
    SLEEPY = "sleepy"            # 困倦
    THINKING = "thinking"        # 思考
    CRYING = "crying"            # 哭泣
    SHOCKED = "shocked"          # 震惊
    FACEPALM = "desk-facepalm"   # 捂脸
    RELAXED = "relaxed"          # 放松
    PROUD = "proud"              # 骄傲
    SKEPTICAL = "skeptical"      # 怀疑
    PRESSURE = "deepseek-pressure"  # 压力
    APOLOGETIC = "apologetic"    # 道歉
    CONFUSED = "desk-confused"   # 困惑
    DONE = "desk-done"           # 完成
    CODING = "desk-coding"       # 编码
    RICE = "deepseek-rice"       # 吃饭


# ═══════════════════════════════════════════════════
#  GIF 动画加载器
# ═══════════════════════════════════════════════════

class GifAnimation:
    """GIF 动画 - 处理棋盘格透明度"""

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
                    # 精确匹配棋盘格的两种灰色
                    if (abs(r - 238) < 5 and abs(g - 237) < 5 and abs(b - 237) < 5) or \
                       (abs(r - 202) < 5 and abs(g - 201) < 5 and abs(b - 202) < 5):
                        new_pixels.append((255, 255, 255, 255))
                    else:
                        new_pixels.append((r, g, b, a))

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


class PngSequence:
    """PNG 帧序列动画"""

    def __init__(self, folder, size=(200, 200)):
        self.frames = []
        self.idx = 0
        full = res(folder)
        if not os.path.isdir(full):
            return
        for f in sorted(os.listdir(full)):
            if f.lower().endswith(".png"):
                try:
                    img = Image.open(os.path.join(full, f)).convert("RGBA")
                    img = img.resize(size, Image.Resampling.LANCZOS)
                    self.frames.append(ImageTk.PhotoImage(img))
                except Exception as e:
                    print(f"[PNG 加载失败] {f}: {e}")

    def current(self):
        return self.frames[self.idx % len(self.frames)] if self.frames else None

    def current_duration(self):
        return 100

    def advance(self):
        if self.frames:
            self.idx = (self.idx + 1) % len(self.frames)


# ═══════════════════════════════════════════════════
#  角色定义
# ═══════════════════════════════════════════════════

CHARACTERS = {
    "deepseek_whale": {
        "name": "DeepSeek 大肥鱼",
        "gif": True,
        "anims": {
            PetState.IDLE: "assets/deepseek_whale/idle.gif",
            PetState.WALKING: "assets/deepseek_whale/hover.gif",
            PetState.CLICKED: "assets/deepseek_whale/success.gif",
            PetState.DRAGGING: "assets/deepseek_whale/working.gif",
        },
    },
    "blue_maid": {
        "name": "蓝发女仆",
        "gif": False,
        "anims": {
            PetState.IDLE: "assets/blue_maid/idle",
            PetState.WALKING: "assets/blue_maid/walk",
            PetState.CLICKED: "assets/blue_maid/click",
            PetState.DRAGGING: "assets/blue_maid/drag",
        },
    },
}


# ═══════════════════════════════════════════════════
#  设置管理
# ═══════════════════════════════════════════════════

class Settings:
    DEFAULTS = {
        "window_x": None,
        "window_y": None,
        "pet_size": 1.0,
        "current_character": "deepseek_whale",
        "random_expression": True,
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

        # 角色切换
        self.menu.add_command(label="切换角色", command=pet.switch_character)

        # 表情子菜单
        self.expr_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="选择表情", menu=self.expr_menu)
        for expr in Expression:
            self.expr_menu.add_command(
                label=expr.name,
                command=lambda e=expr: pet.show_expression(e)
            )

        self.menu.add_separator()

        # 大小调节
        size_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="大小", menu=size_menu)
        size_menu.add_command(label="放大", command=lambda: pet.resize(1.2))
        size_menu.add_command(label="缩小", command=lambda: pet.resize(0.8))
        size_menu.add_command(label="还原", command=lambda: pet.resize(1.0 / pet.scale))

        # 设置
        self.menu.add_separator()
        self._random_var = tk.BooleanVar(value=pet.cfg.get("random_expression", True))
        self.menu.add_checkbutton(label="随机表情", variable=self._random_var,
                                  command=pet.toggle_random_expression)

        self._move_var = tk.BooleanVar(value=pet.cfg.get("auto_move", True))
        self.menu.add_checkbutton(label="自动移动", variable=self._move_var,
                                  command=pet.toggle_auto_move)

        self.menu.add_separator()
        self.menu.add_command(label="退出", command=pet._quit)

    def popup(self, event):
        self.menu.post(event.x_root, event.y_root)


# ═══════════════════════════════════════════════════
#  桌面宠物主类
# ═══════════════════════════════════════════════════

class DesktopPet:
    BASE_SIZE = 200
    CLICK_COOLDOWN = 1000  # 点击冷却时间（毫秒）

    def __init__(self):
        self.cfg = Settings()
        self.state = PetState.IDLE
        self.char = self.cfg.get("current_character", "deepseek_whale")
        self.scale = self.cfg.get("pet_size", 1.0)
        self._drag = {"sx": 0, "sy": 0, "on": False}
        self._cache = {}
        self._tick_job = None
        self._last_click_time = 0
        self._last_activity_time = time.time()
        self._current_expression = None
        self._expression_end_time = 0

        # ── 窗口 ──
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "white")
        self.root.configure(bg="white")

        sz = self._sz()
        self.canvas = tk.Canvas(
            self.root, width=sz, height=sz, bg="white", highlightthickness=0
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
        self.canvas.bind("<Leave>", self._on_leave)
        self.root.protocol("WM_DELETE_WINDOW", self._quit)

        # 快捷键
        self.root.bind("<Control-Shift-P>", lambda e: self.switch_character())
        self.root.bind("<Control-Shift-H>", lambda e: self._toggle_visibility())

        # 菜单
        self._pet_menu = PetMenu(self)

        # 托盘
        self._tray = None
        if HAS_PYSTRAY:
            self._start_tray()

        # 启动
        self.root.deiconify()
        self._show(self.state)
        self._tick()
        self._schedule_move()
        self._schedule_random_expression()
        self._schedule_sleep_check()
        self.root.mainloop()

    def _sz(self):
        return int(self.BASE_SIZE * self.scale)

    # ── 动画 ──

    def _anim(self, state, expression=None):
        # 如果有表情，优先使用表情图片
        if expression and self.char == "deepseek_whale":
            key = (self.char, f"expr_{expression.value}", self.scale)
            if key not in self._cache:
                path = f"assets/deepseek_whale/expressions/{expression.value}.png"
                full_path = res(path)
                if os.path.exists(full_path):
                    sz = (self._sz(), self._sz())
                    try:
                        img = Image.open(full_path).convert("RGBA")
                        img = img.resize(sz, Image.Resampling.LANCZOS)
                        self._cache[key] = ImageTk.PhotoImage(img)
                    except Exception:
                        return None
            return self._cache.get(key)

        # 正常动画
        key = (self.char, state, self.scale)
        if key in self._cache:
            return self._cache[key]
        cdef = CHARACTERS.get(self.char, CHARACTERS["deepseek_whale"])
        path = cdef["anims"].get(state)
        if not path:
            return None
        sz = (self._sz(), self._sz())
        a = GifAnimation(path, sz) if cdef["gif"] else PngSequence(path, sz)
        self._cache[key] = a
        return a

    def _show(self, state, expression=None):
        self.canvas.delete("all")

        # 显示表情
        if expression:
            anim = self._anim(state, expression)
            if anim and isinstance(anim, ImageTk.PhotoImage):
                self.canvas.create_image(0, 0, anchor=tk.NW, image=anim, tags="pet")
                return

        # 显示正常动画
        anim = self._anim(state)
        if anim and anim.current():
            self.canvas.create_image(0, 0, anchor=tk.NW, image=anim.current(), tags="pet")

    def _tick(self):
        # 如果有表情且已过期，清除表情
        if self._current_expression and time.time() > self._expression_end_time:
            self._current_expression = None

        if self._current_expression:
            self._show(self.state, self._current_expression)
        else:
            anim = self._anim(self.state)
            if anim and anim.current():
                anim.advance()
                f = anim.current()
                if f:
                    self.canvas.delete("pet")
                    self.canvas.create_image(0, 0, anchor=tk.NW, image=f, tags="pet")
                duration = anim.current_duration()
            else:
                duration = 100

        self._tick_job = self.root.after(100, self._tick)

    # ── 表情 ──

    def show_expression(self, expr, duration=3.0):
        self._current_expression = expr
        self._expression_end_time = time.time() + duration
        self._show(self.state, expr)

    def _schedule_random_expression(self):
        if self.cfg.get("random_expression", True):
            if random.random() < 0.3:  # 30%概率显示表情
                expr = random.choice(list(Expression))
                self.show_expression(expr, duration=2.0)
        self.root.after(random.randint(10000, 30000), self._schedule_random_expression)

    # ── 睡眠检测 ──

    def _schedule_sleep_check(self):
        idle_time = time.time() - self._last_activity_time
        if idle_time > 300 and self.state == PetState.IDLE:  # 5分钟无操作
            if self.state != PetState.SLEEPING:
                self.state = PetState.SLEEPING
                self.show_expression(Expression.SLEEPY, duration=999)
        self.root.after(10000, self._schedule_sleep_check)

    # ── 鼠标交互 ──

    def _press(self, e):
        self._last_activity_time = time.time()
        self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root
        self._drag["on"] = False

        # 冷却时间检查
        now = time.time() * 1000
        if now - self._last_click_time < self.CLICK_COOLDOWN:
            return
        self._last_click_time = now

        # 随机点击反应
        if self.state != PetState.CLICKED:
            self.state = PetState.CLICKED
            expr = random.choice([
                Expression.SHOCKED,
                Expression.ANGRY,
                Expression.CHEERFUL,
                Expression.FACEPALM,
            ])
            self.show_expression(expr, duration=1.5)
            self.root.after(1500, lambda: self._back_to_idle())

    def _double_click(self, e):
        # 双击触发特殊动画
        self.show_expression(Expression.CHEERFUL, duration=2.0)

    def _on_enter(self, e):
        # 鼠标悬停
        if self.state == PetState.IDLE and not self._current_expression:
            self.show_expression(Expression.CHEERFUL, duration=1.0)

    def _on_leave(self, e):
        pass

    def _drag_move(self, e):
        self._last_activity_time = time.time()
        dx = e.x_root - self._drag["sx"]
        dy = e.y_root - self._drag["sy"]
        if not self._drag["on"] and (abs(dx) > 3 or abs(dy) > 3):
            self._drag["on"] = True
            self.state = PetState.DRAGGING
            self.show_expression(Expression.SHOCKED, duration=2.0)
            self._show(self.state)
        if self._drag["on"]:
            x = self.root.winfo_x() + dx
            y = self.root.winfo_y() + dy
            self.root.geometry(f"+{x}+{y}")
            self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root

    def _release(self, e):
        self._last_activity_time = time.time()
        self.cfg.set("window_x", self.root.winfo_x())
        self.cfg.set("window_y", self.root.winfo_y())
        self.state = PetState.WALKING if self._drag["on"] else PetState.IDLE
        self._show(self.state)
        self._drag["on"] = False

    def _menu_popup(self, event):
        self._pet_menu.popup(event)

    def _back_to_idle(self):
        if self.state == PetState.CLICKED:
            self.state = PetState.IDLE
            self._show(self.state)

    # ── 角色切换 ──

    def switch_character(self):
        keys = list(CHARACTERS.keys())
        i = keys.index(self.char) if self.char in keys else 0
        self.char = keys[(i + 1) % len(keys)]
        self.cfg.set("current_character", self.char)
        self._cache.clear()
        self._show(self.state)

    # ── 缩放 ──

    def resize(self, factor):
        self.scale = round(max(0.3, min(self.scale * factor, 3.0)), 2)
        self.cfg.set("pet_size", self.scale)
        self._cache.clear()
        sz = self._sz()
        self.root.geometry(f"{sz}x{sz}")
        self.canvas.config(width=sz, height=sz)
        self._show(self.state)

    # ── 设置切换 ──

    def toggle_random_expression(self):
        current = self.cfg.get("random_expression", True)
        self.cfg.set("random_expression", not current)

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
        if not self.cfg.get("auto_move", True):
            self._schedule_move()
            return

        if self.state in (PetState.CLICKED, PetState.DRAGGING, PetState.SLEEPING):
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

        if self.state != PetState.WALKING:
            self.state = PetState.WALKING
            self._show(self.state)
            self.root.after(800, self._idle_if_walking)

        self._schedule_move()

    def _idle_if_walking(self):
        if self.state == PetState.WALKING:
            self.state = PetState.IDLE
            self._show(self.state)

    # ── 托盘 ──

    def _start_tray(self):
        try:
            menu = pystray.Menu(
                pystray.MenuItem("显示/隐藏", lambda i, q: self._toggle_visibility(), default=True),
                pystray.MenuItem("切换角色", lambda i, q: self.root.after(0, self.switch_character)),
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
