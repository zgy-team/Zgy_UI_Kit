<div align="center">

<img src="docs/logo.svg" width="80" alt="Zgy UI Kit">

# Zgy UI Kit

**精致、轻量、跨平台的 PySide 桌面组件库**

统一主题、玻璃材质与微交互，让业务工具专注功能，而不必重复设计 UI。

[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.6.1-2E5A6F)](https://github.com/zgy-team/Zgy_UI_Kit/releases)
[![Qt](https://img.shields.io/badge/Qt-PySide2%20%7C%20PySide6-134155)](#兼容性)
[![Python](https://img.shields.io/badge/Python-3.8%2B-618EA5)](#兼容性)

[下载](https://github.com/zgy-team/Zgy_UI_Kit/releases) · [接入指南](docs/usage.md) · [更新记录](CHANGELOG.md)

</div>

## 界面预览

![真实 Qt 组件预览](docs/component-studio.png)

[Liquid Glass](docs/component-studio.png) · [黛青扁平](docs/component-flat.png) · [藏青扁平](docs/component-heritage.png)

## 功能与目标

- [x] 一个 Liquid Glass、两种纯色扁平主题
- [x] 卡片、按钮、下拉框、开关、复选框、进度条与通知
- [x] 自适应侧栏 / 横向标签与轻量动效
- [x] 固定版本、离线缓存与 SHA256 更新校验
- [x] PySide2 / PySide6 双运行时兼容
- [x] 通用更新 API、稳定/指定版本通道、跨宿主启动示例
- [ ] Blender / 其他 DCC 原生 UI 适配示例
- [ ] 更完整的输入、滑块、列表与树形组件
- [ ] 持续精修光学材质、动效及高 DPI 性能

## 快速开始

在已有 PySide2 或 PySide6 的 Python 环境安装固定版本：

```bash
python -m pip install --no-deps "git+https://github.com/zgy-team/Zgy_UI_Kit.git@v1.6.1"
```

```python
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import apply_theme

app = QtWidgets.QApplication.instance()
owns_app = app is None
if owns_app:
    app = QtWidgets.QApplication([])
window = QtWidgets.QWidget()
window.setWindowTitle("My Tool")
apply_theme(window, "liquid-dark")
window.resize(600, 400)
window.show()
if owns_app:
    (getattr(app, "exec", None) or app.exec_)()
```

组件示例、无 pip 安装和版本回退见 [接入指南](docs/usage.md) · [通用更新器](docs/generic-updater.md)。

## 兼容性

| 环境 | 状态 |
| --- | --- |
| Windows · Maya 2024 / 2025 | PySide2 / PySide6，隔离实际运行时已验证 |
| 独立 Python 桌面应用 | PySide2 / PySide6；Windows、Linux |
| Blender / 其他 DCC | Blender 5.2 无 Qt 安全查询已验证；可使用独立 PySide 伴随工具，原生 bpy UI 待适配 |

Liquid 主题为应用内光学模拟，非 Apple 原生 API。NumPy 可选，缺失时自动使用轻量玻璃回退。

## 最近更新

| 版本 | 主要变化 |
| --- | --- |
| **1.6.1** | 移除装饰性背景与昼主题；Liquid Glass 聚焦控件局部光学，另保留黛青、藏青纯色扁平主题 |
| 1.6.0 | 通用独立更新器，正式版/固定版本、缓存激活与回退；单 Qt 绑定保护 |
| 1.5.4 | 柔化背景与卡片材质，优化选区、开关、禁用状态和悬停按压 |
| 1.5.3 | 长页面滚动材质缓存，减少重复计算 |
| 1.5.2 | 修复切页黑边及 Qt6 重绘中断 |
| 1.5.1 | 修复下拉菜单圆角外的黑色矩形 |

[完整版本记录](CHANGELOG.md) · [更新器验收](docs/generic-updater.md) · [问题反馈](https://github.com/zgy-team/Zgy_UI_Kit/issues) · [开发协作](AGENTS.md)

## 开源许可

[Apache-2.0](LICENSE)：可用于独立工具、商业项目或再分发，保留原许可、版权及声明。
发行包内包含 zgy_ui/LICENSE.txt 和 zgy_ui/NOTICE.txt。
宿主、Qt/PySide 等外部运行时仍受各自许可证约束。
