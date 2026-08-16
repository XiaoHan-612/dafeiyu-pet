#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资源预处理脚本
1. 重新处理 idle 帧，去除残留棋盘格灰色像素
2. 表情PNG预缩放到 400x400 存入 expressions_small/
3. 动画帧预缩放到 200x200 基准尺寸
"""

import os
from collections import deque
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
WHALE = os.path.join(BASE, "assets", "deepseek_whale")


def is_checker_gray(r, g, b):
    """判断是否为棋盘格灰色（两种特定灰色）"""
    return (abs(r - 238) < 12 and abs(g - 237) < 12 and abs(b - 237) < 12) or \
           (abs(r - 202) < 12 and abs(g - 202) < 12 and abs(b - 202) < 12)


def clean_checker_remnants(img):
    """
    去除帧中残留的棋盘格灰色像素。
    策略：只清除「从边缘连通」的灰色区域，避免误伤角色身上的灰色。
    """
    img = img.convert("RGBA")
    w, h = img.size
    px = list(img.getdata())

    visited = set()
    queue = deque()

    def is_bg(r, g, b):
        return is_checker_gray(r, g, b)

    # 从四条边开始（仅不透明像素中符合灰度的）
    for x in range(w):
        for y in (0, h - 1):
            i = y * w + x
            r, g, b, a = px[i]
            if a > 0 and is_bg(r, g, b):
                queue.append((x, y))
                visited.add((x, y))
    for y in range(h):
        for x in (0, w - 1):
            i = y * w + x
            r, g, b, a = px[i]
            if a > 0 and is_bg(r, g, b):
                queue.append((x, y))
                visited.add((x, y))

    while queue:
        x, y = queue.popleft()
        i = y * w + x
        r, g, b, a = px[i]
        if a == 0 or not is_bg(r, g, b):
            continue
        px[i] = (r, g, b, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                ni = ny * w + nx
                nr, ng, nb, na = px[ni]
                if na > 0 and is_bg(nr, ng, nb):
                    queue.append((nx, ny))
                    visited.add((nx, ny))

    result = Image.new("RGBA", (w, h))
    result.putdata(px)
    return result


def clean_idle_frames():
    """清理 idle 帧的残留棋盘格"""
    idle_dir = os.path.join(WHALE, "idle")
    if not os.path.isdir(idle_dir):
        print("[跳过] idle 文件夹不存在")
        return
    for f in sorted(os.listdir(idle_dir)):
        if not f.endswith(".png"):
            continue
        path = os.path.join(idle_dir, f)
        img = Image.open(path)
        cleaned = clean_checker_remnants(img)
        cleaned.save(path)
        print(f"[清理] {f}")


def preprocess_expressions():
    """表情PNG预缩放为 400x400"""
    src_dir = os.path.join(WHALE, "expressions")
    dst_dir = os.path.join(WHALE, "expressions_small")
    os.makedirs(dst_dir, exist_ok=True)
    if not os.path.isdir(src_dir):
        print("[跳过] expressions 文件夹不存在")
        return
    for f in os.listdir(src_dir):
        if not f.endswith(".png"):
            continue
        src = os.path.join(src_dir, f)
        dst = os.path.join(dst_dir, f)
        img = Image.open(src).convert("RGBA")
        img = img.resize((400, 400), Image.Resampling.LANCZOS)
        img.save(dst)
        print(f"[缩放] {f} -> expressions_small/")


def preprocess_animations():
    """动画帧预缩放到基准尺寸（idle: 200x217, 其他: 200x200）"""
    for folder in ("idle", "hover", "success", "working"):
        src_dir = os.path.join(WHALE, folder)
        if not os.path.isdir(src_dir):
            print(f"[跳过] {folder} 文件夹不存在")
            continue
        # idle 帧原始比例 384x416 ≈ 200x217，其余 192x208 ≈ 200x217
        if folder == "idle":
            target = (200, 217)
        else:
            target = (200, 217)
        for f in sorted(os.listdir(src_dir)):
            if not f.endswith(".png"):
                continue
            path = os.path.join(src_dir, f)
            img = Image.open(path).convert("RGBA")
            img = img.resize(target, Image.Resampling.LANCZOS)
            img.save(path)
        print(f"[缩放] {folder}/ 帧 -> {target}")


if __name__ == "__main__":
    print("=== 资源预处理开始 ===")
    clean_idle_frames()
    preprocess_expressions()
    preprocess_animations()
    print("=== 资源预处理完成 ===")
