# 大肥鱼桌宠 🐟

基于 DeepSeek 大肥鱼 Q版形象的桌面宠物应用。

## 功能特性

- **16种表情**：开心、生气、困倦、思考、哭泣、震惊、捂脸、放松、骄傲、怀疑、压力、道歉、困惑、完成、编码、吃饭
- **拖动交互**：可以随意拖动宠物到屏幕任意位置
- **自动移动**：宠物会在屏幕上自动走动
- **右键菜单**：选择表情、调整大小、随机表情开关
- **系统托盘**：最小化到系统托盘
- **位置记忆**：记住上次关闭时的位置
- **快捷键**：`Ctrl+Shift+H` 显示/隐藏

## 运行方式

```bash
# 安装依赖
pip install Pillow pystray

# 运行程序
python desktop_pet.py
```

## 打包成 exe

```bash
# 文件夹模式（推荐）
双击运行 build_dir.bat

# 单文件模式
双击运行 build.bat
```

## 项目结构

```
大肥鱼/
├── desktop_pet.py                    # 主程序
├── README.md                         # 说明文档
├── TODO.md                           # 待解决问题
├── build.bat                         # 单文件打包脚本
├── build_dir.bat                     # 文件夹打包脚本
├── requirements.txt                  # 依赖包
├── .gitignore                        # Git忽略文件
└── assets/
    └── deepseek_whale/
        ├── idle.gif                  # 待机动画
        ├── hover.gif                 # 行走动画
        ├── success.gif               # 点击反应
        ├── working.gif               # 拖动效果
        └── expressions/              # 16种表情PNG
            ├── cheerful.png          # 开心
            ├── angry.png             # 生气
            ├── sleepy.png            # 困倦
            └── ...
```

## 待解决问题

- 图片透明度处理（背景去除）
- 表情切换后恢复默认动图的问题

详见 `TODO.md`

## 依赖

- Python 3.7+
- Pillow (图像处理)
- pystray (系统托盘，可选)
