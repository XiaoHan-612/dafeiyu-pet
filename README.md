# 大肥鱼桌宠 🐟 (v1.0.0)

基于 DeepSeek 大肥鱼 Q版形象的桌面宠物应用。

## ✨ 功能特性

- **16种表情**：开心、生气、困倦、思考、哭泣、震惊、捂脸、放松、骄傲、怀疑、压力、道歉、困惑、完成、编码、吃饭
- **4套动画**：待机、行走、点击反应、拖拽
- **拖动交互**：可以随意拖动宠物到屏幕任意位置
- **自动移动**：宠物会在屏幕上自动走动（可开关）
- **右键菜单**：选择表情（保持到下次交互）、调整大小、表情间隔、随机表情开关
- **系统托盘**：最小化到系统托盘（角色图标）
- **位置记忆**：记住上次关闭时的位置
- **快捷键**：`Ctrl+Shift+H` 显示/隐藏
- **单实例锁**：防止重复打开多个宠物

## 📥 下载与运行

### 方式一：直接下载 exe（推荐，无需任何环境）

从 GitHub Release 页面下载：

👉 **https://github.com/XiaoHan-612/dafeiyu-pet/releases**

下载 `DaFeiYuPet-v1.0.0.exe`（57MB），双击即可运行。Windows 提示"未知发布者"时点击"仍要运行"即可。

### 方式二：运行源码（需 Python 3.7+）

```bash
# 1. 克隆仓库
git clone https://github.com/XiaoHan-612/dafeiyu-pet.git

# 2. 安装依赖
pip install Pillow pystray

# 3. 运行
python desktop_pet.py
```

## 🔧 重新打包 exe

```bash
# 双击运行打包脚本
打包工具/打包单文件.bat
```

打包完成后生成 `DaFeiYuPet-v1.0.0.exe`（单文件，含全部资源，可独立分发）。

## 📁 项目结构

```
大肥鱼/
├── DaFeiYuPet-v1.0.0.exe          # 最终成品（单文件，双击即用）
├── desktop_pet.py          # 主程序
├── preprocess_assets.py    # 资源预处理脚本
├── requirements.txt        # Python依赖
├── README.md               # 本文件
├── TODO.md                 # 开发记录
├── 📁文件说明.md            # 每个文件的中文标注
├── .gitignore              # Git忽略规则
├── 打包工具/
│   ├── 打包单文件.bat      # 打包脚本（推荐）
│   ├── 打包文件夹.bat      # 旧方案打包脚本
│   ├── icon.ico            # 程序图标
│   └── DaFeiYuPet-v1.0.0.spec  # 打包配置
└── assets/deepseek_whale/
    ├── idle/               # 待机动画(6帧)
    ├── hover/              # 行走动画(5帧)
    ├── success/            # 点击动画(6帧)
    ├── working/            # 拖拽动画(6帧)
    ├── expressions/        # 16个表情原图
    └── expressions_small/  # 16个表情小图(程序实际加载)
```

## 🖱️ 操作说明

| 操作 | 效果 |
|------|------|
| 左键点击 | 点击反应动画+随机表情 |
| 左键拖动 | 移动宠物位置（播放拖拽动画） |
| 双击 | 开心表情 |
| 鼠标悬停 | 开心表情 |
| 右键 | 弹出菜单（表情/大小/设置/退出） |
| Ctrl+Shift+H | 显示/隐藏 |
| 5分钟无操作 | 自动打瞌睡 |

## 💡 开发提示

- 修改代码后重新打包：双击 `打包工具/打包单文件.bat`
- 修改表情/动画资源：运行 `python preprocess_assets.py` 重新预处理
- 配置文件保存在 `%APPDATA%\DaFeiYuDesktopPet\config.json`

## 依赖

- Python 3.7+
- Pillow (图像处理)
- pystray (系统托盘，可选)
