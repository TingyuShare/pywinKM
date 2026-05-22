# pywinKM

Windows 鼠标键盘录制与回放工具 (Mouse & Keyboard Automation Tool)

## 功能特点

- 🎯 **全局录制** - 记录屏幕上所有的鼠标点击、拖动、滚动和键盘操作
- 🔴 **可视化回放** - 回放时显示红色光标指示点，精确定位
- ⏱️ **时间间隔** - 记录每个操作的时间间隔，回放时精确还原
- 🖱️ **支持操作**
  - 单击 (click)
  - 双击 (dblclick)
  - 拖动 (drag) - 超过10px移动被识别为拖动
  - 滚动 (scroll_up / scroll_down)
  - 键盘输入 (key_down)
- ⚡ **速度控制** - 支持调整回放速度 (0.5x - 10x)
- 🔄 **循环回放** - 支持重复执行多次

## 安装依赖

```bash
pip install pywin32 pynput
```

## 快速开始

### 录制操作

```bash
# 方式1: 3秒内点击目标窗口，然后开始录制
python ops_player.py -R -o my_ops.json

# 方式2: 指定录制时长（10秒后自动停止）
python ops_player.py -R -o my_ops.json -t 10

# 方式3: 手动停止
python ops_player.py -R -o my_ops.json
# ... 进行操作 ...
# 按 ESC 或 Ctrl+C 停止
```

### 回放操作

```bash
# 默认速度回放
python ops_player.py -P -i my_ops.json

# 2倍速回放
python ops_player.py -P -i my_ops.json -s 2

# 0.5倍速慢放
python ops_player.py -P -i my_ops.json -s 0.5

# 重复执行3次
python ops_player.py -P -i my_ops.json -r 3

# 禁用红色光标指示
python ops_player.py -P -i my_ops.json --no-indicator
```

## 参数说明

| 参数 | 说明 |
|------|------|
| `-R, --record` | 录制模式 |
| `-P, --play` | 回放模式 |
| `-o, --output` | 输出文件路径 |
| `-i, --input` | 输入文件路径 |
| `-s, --speed` | 回放速度 (默认1.0) |
| `-r, --repeat` | 重复次数 (默认1) |
| `-t, --time` | 录制时长（秒，0=手动停止） |
| `--no-indicator` | 禁用红点指示器 |

## 录制文件格式

生成的 JSON 文件示例：

```json
{
  "ops": [
    {"action": "click", "dt": 0.523, "ts": 0.523, "x": 500, "y": 200, "button": "left"},
    {"action": "key_down", "dt": 0.100, "ts": 0.623, "key": "h"},
    {"action": "drag", "dt": 0.200, "ts": 0.823, "x1": 100, "y1": 100, "x2": 300, "y2": 300, "button": "left"},
    {"action": "scroll_up", "dt": 0.500, "ts": 1.323, "x": 500, "y": 200, "clicks": 3}
  ],
  "time": "2024-01-01T00:00:00",
  "screen": [1920, 1080],
  "click_count": 5,
  "key_count": 10
}
```

字段说明：
- `action`: 操作类型 (click/dblclick/drag/scroll_up/scroll_down/key_down)
- `dt`: 与上一个操作的时间间隔（秒）
- `ts`: 距离开始的总时间（秒）
- `x`, `y`: 鼠标坐标
- `button`: left/right

## 注意事项

1. 多显示器支持：工具会自动检测并记录每个显示器区域
2. 拖动检测：移动超过10px的操作会被识别为拖动
3. 双击检测：300ms内连续两次点击被识别为双击
4. 管理员权限：部分操作可能需要管理员权限才能执行

## 系统要求

- Windows 10/11
- Python 3.8+
- pywin32
- pynput

## 许可

MIT License