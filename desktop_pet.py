#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面宠物 v4.0 - DeepSeek大肥鱼
透明窗口 | 4套动画 | 表情保持 | 单实例锁
"""

import os
import sys
import json
import random
import time
import tkinter as tk
from tkinter import Menu
from PIL import Image, ImageTk
import threading
import ctypes

try:
    import pystray
    HAS_PYSTRAY = True
except ImportError:
    HAS_PYSTRAY = False


# ── Windows API 常量 ──
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
LWA_COLORKEY = 0x00000001


def get_base_path():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def get_config_path():
    """配置文件放在exe同目录（单文件模式不能放_MEIPASS临时目录）"""
    if getattr(sys, 'frozen', False):
        return os.path.join(os.path.dirname(sys.executable), "config.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def res(relative):
    return os.path.join(get_base_path(), relative)


# ── 透明键色（品红） ──
TRANSPARENT_RGB = (255, 0, 255)


def prepare_transparent(img):
    """
    把图片中所有半透明像素（alpha<255）的RGB强制设为品红。
    这样Tk渲染时半透明像素与品红背景混合后仍是纯品红，
    能被 -transparentcolor 精确匹配，实现干净透明。
    """
    img = img.convert("RGBA")
    data = list(img.getdata())
    new_data = [
        TRANSPARENT_RGB + (a,) if a < 255 else px
        for px, (_, _, _, a) in zip(data, data)
    ]
    img.putdata(new_data)
    return img


# ── 单实例锁（Windows 互斥体） ──

_mutex_handle = None


def acquire_single_instance():
    """尝试获取单实例互斥体，失败说明已有实例在运行"""
    global _mutex_handle
    try:
        kernel32 = ctypes.windll.kernel32
        _mutex_handle = kernel32.CreateMutexW(None, False, "DaFeiYuDesktopPet_Mutex")
        if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            return False
        return True
    except Exception:
        return True  # 非Windows环境不限制


def release_single_instance():
    global _mutex_handle
    if _mutex_handle:
        try:
            ctypes.windll.kernel32.ReleaseMutex(_mutex_handle)
            ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        except Exception:
            pass
        _mutex_handle = None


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
#  动画加载器
# ═══════════════════════════════════════════════════

class PngSequence:
    """PNG帧序列动画"""

    def __init__(self, folder_path, size=(200, 200)):
        self.frames = []
        self.durations = []
        self.idx = 0
        try:
            full_path = res(folder_path)
            if os.path.isdir(full_path):
                files = sorted([f for f in os.listdir(full_path) if f.endswith('.png')])
                for f in files:
                    img = Image.open(os.path.join(full_path, f)).convert('RGBA')
                    img = img.resize(size, Image.Resampling.LANCZOS)
                    img = prepare_transparent(img)
                    self.frames.append(ImageTk.PhotoImage(img))
                self.durations = [100] * len(self.frames)
        except Exception as e:
            print(f"[PNG序列加载失败] {folder_path}: {e}")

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
        "expression_interval": 30,
        "auto_move": True,
    }

    def __init__(self):
        self.path = get_config_path()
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

        # 表情子菜单（手动选择，保持到下次交互）
        self.expr_menu = Menu(self.menu, tearoff=False)
        self.menu.add_cascade(label="😊 选择表情", menu=self.expr_menu)
        for key, name in EXPRESSIONS.items():
            self.expr_menu.add_command(
                label=name,
                command=lambda k=key: pet.set_manual_expression(k)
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
    TRANSPARENT_COLOR = "#ff00ff"  # 品红透明键（实测所有图片无此颜色）

    def __init__(self):
        self.cfg = Settings()
        self.scale = self.cfg.get("pet_size", 1.0)
        self._drag = {"sx": 0, "sy": 0, "on": False}
        self._cache = {}
        self._tick_job = None
        self._last_click_time = 0
        self._last_activity_time = time.time()
        self._is_dragging = False

        # 表情状态
        self._manual_expression = None      # 手动选择的表情（保持到下次交互）
        self._temp_expression = None        # 临时反应表情（几秒后消失）
        self._temp_end_time = 0

        # 动画状态：idle / walking / clicked / dragging
        self._anim_state = "idle"
        self._anim_back_to = None           # 临时动画结束后恢复的动画

        # ── 窗口 ──
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", self.TRANSPARENT_COLOR)
        self.root.configure(bg=self.TRANSPARENT_COLOR)

        sz = self._sz()
        self.canvas = tk.Canvas(
            self.root, width=sz, height=sz,
            bg=self.TRANSPARENT_COLOR, highlightthickness=0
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
        self.root.update()
        # 再次设置透明键（窗口显示后生效更可靠）
        self.root.attributes("-transparentcolor", self.TRANSPARENT_COLOR)
        self._show_current()
        self._tick()
        self._schedule_move()
        self._schedule_random_expression()
        self._schedule_sleep_check()
        self.root.mainloop()

    def _sz(self):
        return int(self.BASE_SIZE * self.scale)

    # ── 资源加载 ──

    def _load_expression(self, key, size):
        """加载表情图片（优先使用预缩放小图）"""
        cache_key = (f"expr_{key}", size)
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 优先小图（400x400预缩放），找不到再缩放原图
        small_path = f"assets/deepseek_whale/expressions_small/{key}.png"
        full_small = res(small_path)
        if not os.path.exists(full_small):
            small_path = f"assets/deepseek_whale/expressions/{key}.png"
        full_path = res(small_path)
        if not os.path.exists(full_path):
            return None

        try:
            img = Image.open(full_path).convert("RGBA")
            img = img.resize(size, Image.Resampling.LANCZOS)
            img = prepare_transparent(img)
            photo = ImageTk.PhotoImage(img)
            self._cache[cache_key] = photo
            return photo
        except Exception as e:
            print(f"[表情加载失败] {key}: {e}")
            return None

    def _load_animation(self, folder, size):
        """加载动画帧序列"""
        cache_key = (f"anim_{folder}", size)
        if cache_key in self._cache:
            return self._cache[cache_key]

        path = f"assets/deepseek_whale/{folder}"
        try:
            anim = PngSequence(path, size)
            self._cache[cache_key] = anim
            return anim
        except Exception as e:
            print(f"[动画加载失败] {folder}: {e}")
            return None

    # ── 显示 ──

    def _show_expression(self, key):
        """在画布上显示静态表情"""
        sz = (self._sz(), self._sz())
        photo = self._load_expression(key, sz)
        if photo:
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=photo, tags="pet")

    def _show_anim_frame(self, folder):
        """在画布上显示动画当前帧"""
        sz = (self._sz(), self._sz())
        anim = self._load_animation(folder, sz)
        if anim and anim.current():
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=anim.current(), tags="pet")

    def _show_current(self):
        """显示当前应该显示的内容"""
        # 优先级：临时表情 > 手动表情 > 动画
        if self._temp_expression:
            self._show_expression(self._temp_expression)
        elif self._manual_expression:
            self._show_expression(self._manual_expression)
        else:
            self._show_anim_frame(self._anim_state)

    def _tick(self):
        """动画刷新（每100ms）"""
        # 临时表情过期检查
        if self._temp_expression and time.time() > self._temp_end_time:
            self._temp_expression = None
            # 临时动画结束，恢复原动画
            if self._anim_back_to:
                self._anim_state = self._anim_back_to
                self._anim_back_to = None

        if self._temp_expression:
            # 显示临时表情
            self._show_expression(self._temp_expression)
        elif self._manual_expression:
            # 手动表情保持，但动画帧也要推进（切换后立即生效）
            self._show_expression(self._manual_expression)
            self._advance_anim()
        else:
            # 播放当前动画
            self._advance_anim()
            self._show_anim_frame(self._anim_state)

        self._tick_job = self.root.after(100, self._tick)

    def _advance_anim(self):
        """推进当前动画帧（即使表情覆盖也在后台推进）"""
        sz = (self._sz(), self._sz())
        anim = self._load_animation(self._anim_state, sz)
        if anim:
            anim.advance()

    # ── 表情控制 ──

    def set_manual_expression(self, key):
        """手动选择表情（保持到下次交互）"""
        self._manual_expression = key
        self._temp_expression = None
        self._anim_back_to = None
        self._show_expression(key)

    def clear_manual_expression(self):
        """清除手动表情，恢复动画"""
        if self._manual_expression:
            self._manual_expression = None
            self._show_current()

    def _show_temp_expression(self, key, duration=1.5):
        """显示临时反应表情（几秒后自动消失）"""
        self._temp_expression = key
        self._temp_end_time = time.time() + duration
        self._show_expression(key)

    def _play_anim_once(self, folder, duration=1.0):
        """临时播放一套动画，结束后恢复原动画"""
        self._anim_back_to = self._anim_state
        self._anim_state = folder
        self._show_anim_frame(folder)
        self.root.after(int(duration * 1000), self._restore_anim)

    def _restore_anim(self):
        if self._anim_back_to:
            self._anim_state = self._anim_back_to
            self._anim_back_to = None

    # ── 随机表情 ──

    def _schedule_random_expression(self):
        if self.cfg.get("random_expression", True) and not self._is_dragging:
            if random.random() < 0.3:
                key = random.choice(list(EXPRESSIONS.keys()))
                self._show_temp_expression(key, duration=2.0)

        interval = self.cfg.get("expression_interval", 30) * 1000
        self.root.after(interval, self._schedule_random_expression)

    def set_expression_interval(self, seconds):
        self.cfg.set("expression_interval", seconds)

    def toggle_random_expression(self):
        current = self.cfg.get("random_expression", True)
        self.cfg.set("random_expression", not current)

    # ── 睡眠检测 ──

    def _schedule_sleep_check(self):
        idle_time = time.time() - self._last_activity_time
        if idle_time > 300 and not self._manual_expression and not self._temp_expression:
            self._show_temp_expression("sleepy", duration=10)
        self.root.after(10000, self._schedule_sleep_check)

    # ── 鼠标交互 ──

    def _press(self, e):
        self._last_activity_time = time.time()
        self._drag["sx"], self._drag["sy"] = e.x_root, e.y_root
        self._drag["on"] = False
        self._is_dragging = False

        # 点击反应：播放 success 动画 + 随机表情
        now = time.time() * 1000
        if now - self._last_click_time > self.CLICK_COOLDOWN:
            self._last_click_time = now
            expr = random.choice(["shocked", "angry", "cheerful", "desk-facepalm"])
            self._play_anim_once("success", duration=1.0)
            self._show_temp_expression(expr, duration=1.5)

    def _double_click(self, e):
        self._show_temp_expression("cheerful", duration=2.0)

    def _on_enter(self, e):
        if not self._temp_expression and not self._is_dragging:
            self._show_temp_expression("cheerful", duration=1.0)

    def _drag_move(self, e):
        self._last_activity_time = time.time()
        dx = e.x_root - self._drag["sx"]
        dy = e.y_root - self._drag["sy"]

        if not self._drag["on"] and (abs(dx) > 3 or abs(dy) > 3):
            self._drag["on"] = True
            self._is_dragging = True
            # 拖拽：播放 working 动画
            self._anim_back_to = self._anim_state
            self._anim_state = "working"
            self._show_anim_frame("working")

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
            # 拖拽结束：恢复原动画，显示放松表情
            self._restore_anim()
            self._show_temp_expression("relaxed", duration=2.0)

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
        self._show_current()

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

        # 移动时播放 hover 动画
        if not self._temp_expression and not self._manual_expression:
            self._anim_state = "hover"
            self._show_anim_frame("hover")
            self.root.after(800, self._back_to_idle)

        self._schedule_move()

    def _back_to_idle(self):
        if self._anim_state == "hover" and not self._is_dragging:
            self._anim_state = "idle"
            self._show_anim_frame("idle")

    # ── 托盘 ──

    def _start_tray(self):
        try:
            menu = pystray.Menu(
                pystray.MenuItem("显示/隐藏", lambda i, q: self._toggle_visibility(), default=True),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("退出", lambda i, q: self.root.after(0, self._quit)),
            )
            # 使用角色形象作为托盘图标（优先小图，带透明通道）
            icon_img = None
            for candidate in (
                "assets/deepseek_whale/expressions_small/cheerful.png",
                "assets/deepseek_whale/expressions/cheerful.png",
                "assets/deepseek_whale/idle/frame_000.png",
            ):
                full = res(candidate)
                if os.path.exists(full):
                    icon_img = Image.open(full).convert("RGBA")
                    icon_img.thumbnail((64, 64), Image.Resampling.LANCZOS)
                    # pystray需要RGB模式
                    bg = Image.new("RGBA", icon_img.size, (0, 0, 0, 0))
                    bg.paste(icon_img, (0, 0), icon_img)
                    icon_img = bg.convert("RGB")
                    break
            if icon_img is None:
                icon_img = Image.new("RGB", (64, 64), (30, 100, 200))
            self._tray = pystray.Icon("大肥鱼桌宠", icon_img, "大肥鱼桌宠", menu)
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
        release_single_instance()
        self.root.quit()
        self.root.destroy()


if __name__ == "__main__":
    if not acquire_single_instance():
        print("桌面宠物已在运行，本实例退出。")
        sys.exit(0)
    DesktopPet()
