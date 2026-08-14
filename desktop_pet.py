#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面宠物 - DeepSeek大肥鱼 & 蓝发女仆
"""

import os
import sys
import json
import random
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


class PetState(Enum):
    IDLE = "idle"
    WALKING = "walking"
    CLICKED = "clicked"
    DRAGGING = "dragging"


class GifAnimation:
    """GIF 动画 - 精确匹配棋盘格颜色"""

    # 棋盘格的两种灰色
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
                    # 精确匹配棋盘格的两种灰色，转为纯白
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


class Settings:
    DEFAULTS = {
        "window_x": None,
        "window_y": None,
        "pet_size": 1.0,
        "current_character": "deepseek_whale",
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


class PetMenu:
    def __init__(self, pet):
        self.pet = pet
        self.menu = Menu(pet.root, tearoff=False)
        self.menu.add_command(label="切换角色", command=pet.switch_character)
        self.menu.add_command(label="放大", command=lambda: pet.resize(1.2))
        self.menu.add_command(label="缩小", command=lambda: pet.resize(0.8))
        self.menu.add_separator()
        self.menu.add_command(label="退出", command=pet._quit)

    def popup(self, event):
        self.menu.post(event.x_root, event.y_root)


class DesktopPet:
    BASE_SIZE = 200

    def __init__(self):
        self.cfg = Settings()
        self.state = PetState.IDLE
        self.char = self.cfg.get("current_character", "deepseek_whale")
        self.scale = self.cfg.get("pet_size", 1.0)
        self._drag = {"sx": 0, "sy": 0, "on": False}
        self._cache = {}
        self._tick_job = None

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
        self.root.protocol("WM_DELETE_WINDOW", self._quit)

        self._pet_menu = PetMenu(self)

        self._tray = None
        if HAS_PYSTRAY:
            self._start_tray()

        # 启动
        self.root.deiconify()
        self._show(self.state)
        self._tick()
        self._schedule_move()
        self.root.mainloop()

    def _sz(self):
        return int(self.BASE_SIZE * self.scale)

    def _anim(self, state):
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

    def _show(self, state):
        a = self._anim(state)
        if not a or not a.current():
            return
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=a.current(), tags="pet")

    def _tick(self):
        a = self._anim(self.state)
        if a and a.current():
            a.advance()
            f = a.current()
            if f:
                self.canvas.delete("pet")
                self.canvas.create_image(0, 0, anchor=tk.NW, image=f, tags="pet")
            duration = a.current_duration()
        else:
            duration = 100
        self._tick_job = self.root.after(duration, self._tick)

    def _press(self, e):
        self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root
        self._drag["on"] = False
        if self.state != PetState.CLICKED:
            self.state = PetState.CLICKED
            self._show(self.state)

    def _drag_move(self, e):
        dx = e.x_root - self._drag["sx"]
        dy = e.y_root - self._drag["sy"]
        if not self._drag["on"] and (abs(dx) > 3 or abs(dy) > 3):
            self._drag["on"] = True
            self.state = PetState.DRAGGING
            self._show(self.state)
        if self._drag["on"]:
            x = self.root.winfo_x() + dx
            y = self.root.winfo_y() + dy
            self.root.geometry(f"+{x}+{y}")
            self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root

    def _release(self, e):
        self.cfg.set("window_x", self.root.winfo_x())
        self.cfg.set("window_y", self.root.winfo_y())
        self.state = PetState.WALKING if self._drag["on"] else PetState.IDLE
        self._show(self.state)
        self._drag["on"] = False

    def _menu_popup(self, event):
        self._pet_menu.popup(event)

    def switch_character(self):
        keys = list(CHARACTERS.keys())
        i = keys.index(self.char) if self.char in keys else 0
        self.char = keys[(i + 1) % len(keys)]
        self.cfg.set("current_character", self.char)
        self._cache.clear()
        self._show(self.state)

    def resize(self, factor):
        self.scale = round(max(0.3, min(self.scale * factor, 3.0)), 2)
        self.cfg.set("pet_size", self.scale)
        self._cache.clear()
        sz = self._sz()
        self.root.geometry(f"{sz}x{sz}")
        self.canvas.config(width=sz, height=sz)
        self._show(self.state)

    def _schedule_move(self):
        self.root.after(random.randint(3000, 6000), self._do_move)

    def _do_move(self):
        if self.state in (PetState.CLICKED, PetState.DRAGGING):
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

    def _start_tray(self):
        try:
            menu = pystray.Menu(
                pystray.MenuItem("显示/隐藏", lambda i, q: self._tray_toggle(), default=True),
                pystray.MenuItem("切换角色", lambda i, q: self.root.after(0, self.switch_character)),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("退出", lambda i, q: self.root.after(0, self._quit)),
            )
            icon = Image.new("RGB", (64, 64), (30, 100, 200))
            self._tray = pystray.Icon("大肥鱼桌宠", icon, "大肥鱼桌宠", menu)
            threading.Thread(target=self._tray.run, daemon=True).start()
        except Exception as e:
            print(f"[托盘] {e}")

    def _tray_toggle(self):
        if self.root.winfo_viewable():
            self.root.withdraw()
        else:
            self.root.deiconify()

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
