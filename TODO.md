# 桌面宠物 - 开发记录 (v1.0.0)

## ✅ v1.0.0 已完成（2026-08-16）

### 功能
- 16种表情（中文菜单）、4套动画（待机/行走/点击/拖拽）
- 透明窗口（品红透明键方案）
- 拖动交互、自动移动、右键菜单、系统托盘
- 单实例锁、位置记忆、随机表情（间隔可调）
- 打包为单文件exe（可独立运行，无需Python）

### 版本历史
| 版本 | 内容 |
|------|------|
| v1.0.0 | 正式版：透明窗口修复、4套动画、单实例锁、exe打包、GitHub发布 |
| v0.4.0 | 透明窗口修复（品红键）、4套动画接入、表情保持、单实例锁 |
| v0.3.0 | 表情中文菜单、移除角色切换、表情间隔可调 |
| v0.2.0 | 16种表情、快捷键、悬停/双击交互 |
| v0.1.0 | 基础功能：拖动、点击、自动移动 |

## 🚧 遗留问题（待处理）

- [ ] 动画帧率固定100ms，可考虑按原始GIF的duration播放
- [ ] 自动移动时行走动画（hover）只播放800ms
- [ ] GitHub Release 中 exe 文件名为 default.exe（中文文件名编码问题，待修正）

## 📁 项目结构

```
大肥鱼/
├── DaFeiYuPet-v1.0.0.exe          # 最终成品（单文件）
├── desktop_pet.py          # 主程序
├── preprocess_assets.py    # 资源预处理脚本
├── requirements.txt        # 依赖
├── README.md               # 项目说明
├── TODO.md                 # 本文件
├── 📁文件说明.md            # 中文标注
├── 打包工具/               # 打包脚本+图标+配置
└── assets/deepseek_whale/  # 动画和表情资源
```

## 📦 GitHub

- 仓库：https://github.com/XiaoHan-612/dafeiyu-pet
- Release：https://github.com/XiaoHan-612/dafeiyu-pet/releases
