# HandHalo - AI 手势控制系统

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[English](README.md) | 简体中文

HandHalo 是一个基于 AI 的手势识别系统，让你通过摄像头捕捉的手势来控制电脑。

## ✨ 功能特性

- 🖐 **手部追踪**: 使用 MediaPipe 实时检测 21 个手部关键点
- 🦴 **骨骼可视化**: 实时显示手部骨骼和关节
- 🖱️ **鼠标控制**: 通过手势移动光标、点击和拖拽
- 📸 **系统操作**: 截图、音量控制、媒体播放控制
- ⚙️ **灵活配置**: 基于 JSON 的手势-动作绑定
- 🎯 **动作序列**: 复杂动作如"抓握"（张开手掌 → 握拳）
- 🖥️ **系统托盘**: 后台运行，不干扰工作

## 🎬 演示

https://github.com/user-attachments/assets/d7556326-8b9f-412e-8858-48b5bb138ea8

### 截图

| 摄像头视图 | 纯骨骼视图 |
|-----------|-----------|
| ![摄像头](docs/screenshot_camera.png) | ![骨骼](docs/screenshot_skeleton.png) |

## 📋 环境要求

- Python 3.8+
- Windows 10/11（其他系统功能可能受限）
- 摄像头

## 🚀 安装

```bash
# 克隆仓库
git clone https://github.com/yourusername/HandHalo.git
cd HandHalo

# 安装依赖
pip install -r requirements.txt
```

## 🎮 使用方法

### 快速开始

```bash
# 启动并显示预览窗口
python main.py --preview

# 最小化到系统托盘启动
python main.py

# 列出可用摄像头
python main.py --list-cameras

# 使用指定摄像头
python main.py --camera 1
```

### 支持的手势

| 手势 | 描述 | 默认绑定 |
|-----|------|---------|
| ☝️ 指向 | 食指伸直 | 鼠标移动 |
| 👊 拳头 | 所有手指弯曲 | "抓握"动作的一部分 |
| ✋ 张开 | 所有手指伸直 | "抓握"动作的一部分 |
| 👌 捏合 | 拇指和食指靠近 | 鼠标点击 |

### 动作序列

| 动作 | 触发序列 | 绑定操作 |
|-----|---------|---------|
| **抓握** | 张开手掌 → 握拳 | 截图 |
| **释放** | 握拳 → 张开手掌 | - |
| **点击** | 快速捏合 | 鼠标点击 |

## ⚙️ 配置

编辑 `configs/default.json` 来自定义手势和动作：

```json
{
  "bindings": [
    {
      "name": "截图",
      "binding_type": "action",
      "action_type_name": "grab",
      "action_target_type": "system",
      "action": "screenshot"
    }
  ]
}
```

## 🖼️ 界面控制

- **显示摄像头**: 切换摄像头画面显示
- **镜像**: 镜像摄像头画面
- **显示面板**: 切换控制面板
- **置顶**: 保持窗口在最前

## 📁 项目结构

```
HandHalo/
├── src/
│   ├── core/          # 手部检测与手势识别
│   ├── actions/       # 鼠标、键盘、系统操作
│   ├── bindings/      # 手势-动作绑定引擎
│   ├── ui/            # 图形界面 (PyQt6)
│   └── utils/         # 工具函数
├── configs/           # 配置文件
├── docs/              # 文档和演示视频
├── main.py            # 入口程序
└── requirements.txt   # 依赖列表
```

## 🤝 贡献

欢迎提交 Pull Request！重大变更请先开 Issue 讨论。

## 📝 许可证

[MIT](LICENSE)

## 🙏 致谢

- [MediaPipe](https://mediapipe.dev/) - Google 的手部追踪解决方案
- [PyAutoGUI](https://pyautogui.readthedocs.io/) - 跨平台 GUI 自动化
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - GUI 框架
