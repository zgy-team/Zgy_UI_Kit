# Blender 宿主适配说明

## 边界前提

Blender 的原生界面（`bpy.types.Panel`、`bpy.types.Operator`、`UIList`）基于 Blender 自有 OpenGL/Vulkan 渲染管线，**不是 Qt 控件树**，且 Blender 官方发行版不内置 PySide。
Zgy UI Kit 不假装可以直接替换 Blender 原生面板，也不在 Blender 进程内强行注入第二个事件循环。

## 推荐方案：独立进程伴生窗口

采用标准库进程桥接（详见 [blender_companion.py](../examples/blender_companion.py)）：

1. **Blender 侧（纯标准库，零 Qt 导入）**
   - 直接导入 `CompanionClient`（或复制 JSON-lines 协议辅助代码），零 PySide 依赖。
   - 在用户显式点击操作按钮时，通过 `subprocess.Popen` 启动外部已安装 PySide2/PySide6 与 `zgy_ui` 的 Python 进程。
   - 通过 `stdin` / `stdout` 的换行分隔 JSON 协议同步场景对象、主题切换与选择结果（不监听外部网络端口，不要求凭证）。
   - 版本检查与离线缓存可直接在 Blender 内调用纯标准库的 `zgy_ui/update.py` 完成。
2. **伴生窗口侧（外部 Python + PySide + `zgy_ui`）**
   - 独立拥有自己的 `QApplication` 与事件循环。
   - 使用后台阻塞读线程将 `stdin` JSON 命令转发为 Qt `Signal`（无空转轮询定时器），窗口关闭或 `stdin` EOF 时优雅退出。

## 在 Blender 插件中的最小桥接思路

```python
# Blender 插件侧仅使用 Python 标准库，不 import PySide
from examples.blender_companion import CompanionClient

client = CompanionClient("/path/to/qt-venv/bin/python", theme="liquid-dark")
client.start()
ready = client.recv()  # {"event": "ready", ...}
client.send({"cmd": "set_items", "items": ["Camera", "HeroMesh", "GroomCurves"]})
# 关闭或卸载插件时：
client.close()
```

## 本地验证

```bash
python examples/blender_companion.py --probe
QT_QPA_PLATFORM=offscreen python examples/blender_companion.py --demo-pipe
```

`--demo-pipe` 在离屏 Qt 下真实启动子进程并完成 `ready → ping/pong → set_items → set_theme → select_current → quit` 完整往返与干净退出验证。
