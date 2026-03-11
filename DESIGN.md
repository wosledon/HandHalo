# HandHalo - 手势识别绑定操作系统设计文档

## 项目概述

HandHalo 是一个基于摄像头的手势识别系统，允许用户通过手势绑定自定义操作，如抓握触发截图、挥手控制媒体等。

## 核心功能

### 1. 手势识别模块
- **实时检测**: 使用 MediaPipe Hands 进行 21 个手部关键点检测
- **手势分类**: 支持预定义手势（抓握、张开、指向、OK、剪刀手等）
- **自定义手势**: 允许用户录制并训练自定义手势
- **左右手区分**: 支持左手/右手独立绑定

### 2. 操作绑定系统
- **系统操作**: 截图、音量控制、媒体播放/暂停等
- **应用控制**: 启动程序、发送快捷键
- **鼠标模拟**: 移动光标、点击、滚动
- **宏录制**: 录制并回放一系列操作
- **Python 脚本**: 支持自定义 Python 回调函数

### 3. 配置管理
- **配置文件**: JSON 格式存储手势-操作映射
- **配置文件切换**: 支持多套配置方案（游戏、办公、演示等场景）
- **导入/导出**: 分享和备份配置

### 4. 用户界面
- **系统托盘**: 最小化到托盘，不干扰工作
- **手势可视化**: 实时显示检测到的手势和关键点
- **骨骼渲染**: 3D 风格手部骨架连线，支持镜像显示
- **绑定编辑器**: 可视化配置手势与操作的映射
- **调试模式**: 显示 FPS、检测置信度、坐标信息

## 技术架构

```
HandHalo/
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── detector.py          # 手势检测核心
│   │   ├── gesture_recognizer.py # 手势识别分类
│   │   └── config_manager.py    # 配置管理
│   ├── actions/
│   │   ├── __init__.py
│   │   ├── base_action.py       # 操作基类
│   │   ├── system_actions.py    # 系统操作（截图、音量等）
│   │   ├── input_actions.py     # 输入模拟（鼠标、键盘）
│   │   └── custom_actions.py    # 自定义操作
│   ├── bindings/
│   │   ├── __init__.py
│   │   ├── binding_engine.py    # 绑定引擎
│   │   └── trigger_types.py     # 触发类型（即时、持续、组合）
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── tray_app.py          # 系统托盘应用
│   │   ├── gesture_preview.py   # 手势预览窗口
│   │   └── config_dialog.py     # 配置对话框
│   └── utils/
│       ├── __init__.py
│       ├── camera.py            # 摄像头管理
│       └── helpers.py           # 工具函数
├── configs/
│   ├── default.json             # 默认配置
│   ├── gaming.json              # 游戏场景配置示例
│   └── presentation.json        # 演示场景配置示例
├── models/
│   └── custom_gestures/         # 自定义手势模型
├── tests/
│   └── ...
├── main.py                      # 程序入口
├── requirements.txt
└── README.md
```

## 手势定义

### 手部关键点索引 (MediaPipe Hands)

```
    8   12  16  20      # 指尖
    |   |   |   |
    7   11  15  19      # 第二关节
    |   |   |   |
    6   10  14  18      # 第一关节
    |   |   |   |
4---5---9---13--17      # 指根
 \               /
  3             |
   \            |
    2           |
     \          |
      1         |
       \        |
        0       |       # 手腕 (WRIST)
```

| 索引 | 名称 | 说明 |
|-----|------|------|
| 0 | WRIST | 手腕 |
| 1-4 | THUMB | 拇指 (CMC, MCP, IP, TIP) |
| 5-8 | INDEX | 食指 (MCP, PIP, DIP, TIP) |
| 9-12 | MIDDLE | 中指 (MCP, PIP, DIP, TIP) |
| 13-16 | RING | 无名指 (MCP, PIP, DIP, TIP) |
| 17-20 | PINKY | 小指 (MCP, PIP, DIP, TIP) |

### 骨骼连接定义

```python
HAND_CONNECTIONS = [
    # 手腕到各指根
    (0, 1),    # 手腕 - 拇指根
    (0, 5),    # 手腕 - 食指根
    (0, 9),    # 手腕 - 中指根
    (0, 13),   # 手腕 - 无名指根
    (0, 17),   # 手腕 - 小指根
    
    # 拇指
    (1, 2), (2, 3), (3, 4),
    
    # 食指
    (5, 6), (6, 7), (7, 8),
    
    # 中指
    (9, 10), (10, 11), (11, 12),
    
    # 无名指
    (13, 14), (14, 15), (15, 16),
    
    # 小指
    (17, 18), (18, 19), (19, 20),
    
    # 指根连线（手掌）
    (1, 5),    # 拇指-食指
    (5, 9),    # 食指-中指
    (9, 13),   # 中指-无名指
    (13, 17),  # 无名指-小指
]
```

### 预定义手势

| 手势名称 | 描述 | 关键点特征 |
|---------|------|-----------|
| `fist` | 拳头/抓握 | 所有指尖靠近掌心 |
| `open_palm` | 张开手掌 | 所有手指伸直张开 |
| `pointing` | 指向 | 食指伸直，其他弯曲 |
| `peace` | 剪刀手 | 食指和中指伸直 |
| `ok` | OK 手势 | 拇指食指成圈，其他伸直 |
| `thumbs_up` | 点赞 | 拇指伸直向上，其他握拳 |
| `thumbs_down` | 差评 | 拇指伸直向下，其他握拳 |
| `swipe_left` | 左滑 | 手掌快速向左移动 |
| `swipe_right` | 右滑 | 手掌快速向右移动 |
| `index_pointing` | 食指指向 | 仅食指伸直，其他弯曲 |
| `pinch` | 捏合 | 拇指与食指距离小于阈值 |

### 手势状态

- `ENTER`: 手势刚被识别（触发一次）
- `HOLD`: 手势持续保持（可配置重复触发间隔）
- `EXIT`: 手势消失（触发一次）

## 操作类型

### 系统操作

```python
{
    "type": "system",
    "action": "screenshot",           # 截图
    "params": {"save_path": "~/Pictures"}
}
```

| 操作名称 | 参数 | 说明 |
|---------|------|------|
| `screenshot` | `save_path`, `fullscreen` | 屏幕截图 |
| `volume_up` | `step` | 增加音量 |
| `volume_down` | `step` | 降低音量 |
| `volume_mute` | - | 静音切换 |
| `media_play_pause` | - | 播放/暂停 |
| `media_next` | - | 下一首 |
| `media_prev` | - | 上一首 |
| `lock_screen` | - | 锁屏 |
| `brightness_up` | `step` | 增加亮度 |
| `brightness_down` | `step` | 降低亮度 |

### 输入模拟

```python
{
    "type": "input",
    "action": "hotkey",
    "params": {"keys": ["ctrl", "alt", "t"]}
}
```

| 操作名称 | 参数 | 说明 |
|---------|------|------|
| `mouse_move` | `dx`, `dy` 或 `absolute`, `x`, `y` | 移动鼠标 |
| `mouse_click` | `button` (left/right/middle), `count` | 鼠标点击 |
| `mouse_scroll` | `amount` | 鼠标滚动 |
| `key_press` | `key` | 按键 |
| `hotkey` | `keys` | 组合键 |
| `type_text` | `text` | 输入文本 |

### 鼠标控制模式

通过手势实现完整的鼠标替代方案：

#### 模式一：食指追踪（推荐）
| 手势 | 功能 | 说明 |
|-----|------|------|
| 单食指伸直 | 移动光标 | 食指指尖映射到屏幕位置 |
| 食指+拇指捏合 | 左键点击 | 两指距离小于阈值触发 |
| 食指+中指伸直 | 右键点击 | 双指并拢时触发右键 |
| 握拳 | 拖拽 | 保持抓握状态进行拖拽 |
| 手掌张开 | 滚动 | 上下移动控制滚轮 |

#### 模式二：手掌追踪
| 手势 | 功能 | 说明 |
|-----|------|------|
| 手掌张开 | 移动光标 | 手掌中心或食指指尖追踪 |
| 抓握 | 左键按住 | 用于拖拽操作 |
| OK手势 | 左键点击 | 拇指食指捏合 |
| 点赞 | 右键点击 | 拇指竖起 |

#### 鼠标控制配置参数

```json
{
    "mouse_control": {
        "enabled": true,
        "mode": "index_finger",      // index_finger / palm
        "tracking_hand": "right",     // right / left / any
        "screen_mapping": {
            "method": "absolute",     // absolute / relative
            "smooth_factor": 0.5,       // 平滑系数 0-1
            "sensitivity": 1.5,         // 灵敏度倍数
            "dead_zone": 0.05           // 死区范围
        },
        "gestures": {
            "move": "index_extended",   // 移动手势
            "left_click": "pinch",      // 左键手势
            "right_click": "two_finger", // 右键手势
            "drag": "fist",             // 拖拽手势
            "scroll": "open_palm"       // 滚动手势
        },
        "click": {
            "pinch_threshold": 0.05,    // 捏合触发阈值（手指距离）
            "click_cooldown": 0.3,      // 点击冷却时间（秒）
            "dwell_click": false,       // 悬停点击
            "dwell_time": 1.0           // 悬停触发时间
        }
    }
}
```

#### 坐标映射方案

**绝对映射**（推荐）：
- 摄像头画面直接映射到屏幕
- 食指在画面左上角 = 鼠标在屏幕左上角
- 适合固定姿势操作

```python
# 伪代码
screen_x = index_tip_x * screen_width
screen_y = index_tip_y * screen_height
```

**相对映射**：
- 检测手指移动 delta，累加到鼠标位置
- 类似传统鼠标的工作方式
- 适合大范围移动

```python
# 伪代码
delta_x = (index_tip_x - prev_x) * sensitivity
mouse_x += delta_x
```

### 应用控制

```python
{
    "type": "app",
    "action": "launch",
    "params": {"command": "notepad.exe"}
}
```

| 操作名称 | 参数 | 说明 |
|---------|------|------|
| `launch` | `command`, `args` | 启动程序 |
| `focus` | `window_title` | 激活窗口 |
| `close` | `window_title` | 关闭窗口 |

### 自定义脚本

```python
{
    "type": "script",
    "action": "execute",
    "params": {
        "file": "scripts/my_script.py",
        "function": "on_gesture",
        "args": ["arg1", "arg2"]
    }
}
```

## 配置文件格式

```json
{
    "version": "1.0",
    "settings": {
        "camera": {
            "device_id": 0,
            "width": 640,
            "height": 480,
            "fps": 30
        },
        "detection": {
            "confidence_threshold": 0.7,
            "tracking_confidence": 0.5,
            "max_num_hands": 2
        },
        "ui": {
            "show_preview": true,
            "preview_opacity": 0.8,
            "window_always_on_top": true,
            "window_position": "bottom_right",
            "visualization": {
                "show_landmarks": true,
                "show_skeleton": true,
                "show_connections": true,
                "show_gesture_name": true,
                "show_tracking_info": true,
                "mirror_camera": true,
                "landmark_style": {
                    "point_color": [0, 255, 0],
                    "point_radius": 4,
                    "connection_color": [255, 255, 255],
                    "connection_thickness": 2
                },
                "skeleton_style": {
                    "wrist_color": [255, 0, 0],
                    "thumb_color": [0, 255, 0],
                    "index_color": [0, 0, 255],
                    "middle_color": [255, 255, 0],
                    "ring_color": [255, 0, 255],
                    "pinky_color": [0, 255, 255],
                    "joint_radius": 6,
                    "bone_thickness": 3
                }
            }
        }
    },
    "bindings": [
        {
            "name": "截图",
            "enabled": true,
            "gesture": {
                "type": "fist",
                "hand": "right",
                "trigger": "enter"
            },
            "action": {
                "type": "system",
                "action": "screenshot",
                "params": {"save_path": "~/Pictures/Screenshots"}
            },
            "cooldown": 1.0
        },
        {
            "name": "鼠标控制-移动",
            "enabled": true,
            "gesture": {
                "type": "index_pointing",
                "hand": "right",
                "trigger": "hold"
            },
            "action": {
                "type": "mouse",
                "action": "move",
                "params": {
                    "tracking_point": "index_tip",
                    "smooth": 0.5,
                    "sensitivity": 1.5
                }
            }
        },
        {
            "name": "鼠标控制-左键点击",
            "enabled": true,
            "gesture": {
                "type": "pinch",
                "hand": "right",
                "trigger": "enter"
            },
            "action": {
                "type": "mouse",
                "action": "click",
                "params": {"button": "left"}
            },
            "cooldown": 0.3
        },
        {
            "name": "鼠标控制-拖拽",
            "enabled": true,
            "gesture": {
                "type": "fist",
                "hand": "right",
                "trigger": "hold"
            },
            "action": {
                "type": "mouse",
                "action": "drag",
                "params": {"button": "left"}
            }
        },
        {
            "name": "播放/暂停",
            "enabled": true,
            "gesture": {
                "type": "ok",
                "hand": "any",
                "trigger": "enter"
            },
            "action": {
                "type": "system",
                "action": "media_play_pause"
            },
            "cooldown": 0.5
        }
    ]
}
```

## 触发类型

| 触发类型 | 说明 | 适用场景 |
|---------|------|---------|
| `enter` | 手势刚被识别时触发一次 | 截图、切换歌曲 |
| `exit` | 手势消失时触发一次 | 结束拖拽 |
| `hold` | 手势持续时重复触发 | 音量调节、滚动 |
| `toggle` | 交替触发两种状态 | 播放/暂停 |

## 依赖库

```
# 核心依赖
opencv-python>=4.8.0      # 摄像头和视频处理
mediapipe>=0.10.0         # 手势检测
numpy>=1.24.0             # 数值计算

# 输入模拟
pyautogui>=0.9.54         # 鼠标键盘模拟
pynput>=1.7.6             # 高级输入控制

# 系统操作
Pillow>=10.0.0            # 截图处理
screen-brightness-control>=0.21.0  # 亮度控制
pycaw>=20230407           # Windows 音量控制 (Windows only)
pywin32>=306              # Windows API (Windows only)

# GUI
PyQt6>=6.5.0              # 桌面界面 (可选，可用 tkinter 替代)
pystray>=0.19.4           # 系统托盘

# 配置和工具
pydantic>=2.0.0           # 配置验证
click>=8.1.0              # CLI 支持
```

## 开发路线图

### Phase 1: 基础功能 (MVP)
- [ ] 摄像头捕获和 MediaPipe 集成
- [ ] 基础手势识别（拳头、张开、食指指向）
- [ ] 手部骨骼可视化（21关键点 + 连线）
- [ ] 鼠标控制（移动、点击、拖拽）
- [ ] 系统操作（截图、音量）
- [ ] 简单配置文件
- [ ] 命令行运行

### Phase 2: 完善功能
- [ ] 系统托盘 GUI
- [ ] 可视化配置界面
- [ ] 更多预定义手势
- [ ] 鼠标模拟控制
- [ ] 配置文件管理

### Phase 3: 高级功能
- [ ] 自定义手势训练
- [ ] 宏录制和回放
- [ ] 多配置文件切换
- [ ] 手势组合（序列）
- [ ] 插件系统

### Phase 4: 优化和扩展
- [ ] 性能优化（降低 CPU/GPU 占用）
- [ ] 多摄像头支持
- [ ] 网络 API（远程控制）
- [ ] 跨平台完善（Windows/macOS/Linux）

## 可视化效果

### 骨骼渲染样式

**2D 简洁风格**:
```
    ●───●───●───●       # 手指线条 + 关节圆点
    │
●───●───●───●───●
 \
  ●───●───●───●
```

**3D 立体风格**:
- 不同手指使用不同颜色（拇指绿、食指蓝、中指黄等）
- 关节大小随深度变化（近的更大）
- 添加阴影效果增强立体感

**信息叠加**:
- 手势名称标签（如 "FIST - 抓握"）
- 置信度百分比
- 追踪的手（Left/Right）
- 食指指尖坐标（用于鼠标控制时显示）

### 窗口模式

| 模式 | 说明 |
|-----|------|
| `floating` | 悬浮窗，可拖动，适合调试 |
| `docked_top` | 顶部停靠，不占工作区 |
| `docked_bottom` | 底部停靠 |
| `minimal` | 最小模式，仅显示手势图标 |
| `hidden` | 隐藏，仅系统托盘运行 |

## 使用示例

### 启动程序

```bash
# 使用默认配置
python main.py

# 指定配置文件
python main.py --config configs/gaming.json

# 调试模式（显示摄像头预览和骨骼）
python main.py --debug

# 仅显示骨骼预览，不执行操作
python main.py --preview-only

# 最小模式（仅系统托盘）
python main.py --minimal
```

### 添加自定义绑定（代码方式）

```python
from src.core.config_manager import ConfigManager
from src.bindings.binding_engine import BindingEngine

config = ConfigManager.load("configs/default.json")

# 添加新绑定
config.add_binding(
    name="打开终端",
    gesture={"type": "pointing", "hand": "right", "trigger": "enter"},
    action={"type": "input", "action": "hotkey", "params": {"keys": ["win", "r"]}},
    cooldown=1.0
)

config.save()
```

## 注意事项

1. **隐私保护**: 所有图像处理在本地完成，不上传任何数据
2. **性能优化**: 支持调整检测频率和分辨率以平衡性能和精度
3. **冲突处理**: 当多个手势同时检测到时，按置信度优先级处理
4. **误触防护**: 支持设置手势保持时间、冷却时间等防误触机制

## 许可证

MIT License
