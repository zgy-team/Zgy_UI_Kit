<div align="center">

<img src="docs/logo.svg" width="80" alt="Zgy UI Kit">

# Zgy UI Kit

**精致、轻量、跨平台的 PySide 桌面组件库**

统一设计令牌、Liquid Glass 光学材质与克制动效，让 DCC 工具保持清晰、一致、可访问的界面。

[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.8.0-2E5A6F)](https://github.com/zgy-team/Zgy_UI_Kit/releases)
[![Qt](https://img.shields.io/badge/Qt-PySide2%20%7C%20PySide6-134155)](#兼容性)
[![Python](https://img.shields.io/badge/Python-3.8%2B-618EA5)](#兼容性)

[下载](https://github.com/zgy-team/Zgy_UI_Kit/releases) · [接入指南](docs/usage.md) · [组件手册](docs/components.md) · [更新记录](CHANGELOG.md)

</div>

## 界面预览

![真实 Qt 组件预览](docs/component-studio.png)

[Liquid Glass](docs/component-studio.png) · [黛青扁平](docs/component-flat.png) · [藏青扁平](docs/component-heritage.png) · [树 / 表格 / 标签页 / 分割器](docs/component-overlays-data.png) · [菜单](docs/component-menu.png) · [弹窗](docs/component-dialog.png)

以上预览全部来自同一套真实 Qt 控件渲染：主题只改变色彩与材质，不改变布局尺寸。

## 功能与目标

- [x] 单一设计令牌源：字体、字号、间距、圆角、控件高度、状态与动效时长
- [x] 一套 Liquid Glass 光学材质主题，以及黛青、藏青两套现代扁平主题；无装饰背景图
- [x] 按钮、输入框、数字输入、下拉框、滑块、复选框、开关、搜索框、标签页 / 侧栏、卡片、滚动条、进度条、树 / 列表 / 表格、菜单、Tooltip、弹窗、通知、空状态、单行省略文本与分割器
- [x] 主题只改变表现，不改变布局：切换主题不引发布局跳动，命中区域保持稳定
- [x] 每个控件保留 Qt 原生键盘、焦点与禁用语义；隐藏或缩减动效时动画立即收敛
- [x] 交互预览、真实 Qt 截图、完整状态矩阵与最小调用示例
- [x] 固定版本、离线缓存、SHA256 校验与离线回退的更新通道
- [x] PySide2 / PySide6 双运行时兼容，不创建额外 QApplication
- [x] 树 / 表格 / 标签页 / 分割器 / 菜单 / 对话框 / Tooltip 的完整状态文档与预览
- [ ] 真实物理 100 / 125 / 150% 显示器压测与性能自动降级策略
- [ ] Blender 等宿主原生 UI 适配示例（不假设其原生界面支持 Qt）

## 快速开始

在已有 PySide2 或 PySide6 的 Python 环境安装固定版本：

```bash
python -m pip install --no-deps "git+https://github.com/zgy-team/Zgy_UI_Kit.git@v1.8.0"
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
layout = QtWidgets.QVBoxLayout(window)
# 在这里放入 zgy_ui 组件
apply_theme(window, "liquid-dark")   # 只作用于本窗口树
window.resize(640, 420)
window.show()
if owns_app:
    (getattr(app, "exec", None) or app.exec_)()
```

### 最小调用示例：搜索、滑块与空状态

```python
from zgy_ui.qt import QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import GlassCard
from zgy_ui.controls import SearchField, MotionSlider, EmptyState, Divider

app = w.QApplication.instance() or w.QApplication([])
window = w.QWidget()
layout = w.QVBoxLayout(window)

card = GlassCard("采样设置")
layout.addWidget(card)

card.content.addWidget(SearchField("搜索预设…", "默认预设"))
slider = MotionSlider()
slider.setRange(0, 100)
slider.setValue(68)
slider.setAccessibleName("采样密度")
card.content.addWidget(slider)
card.content.addWidget(Divider())
card.content.addWidget(EmptyState("暂无收藏预设", "调整参数后保存，常用预设会出现在这里。", "保存预设", lambda: None))
layout.addStretch(1)

apply_theme(window, "liquid-dark")
window.resize(560, 460)
window.show()
```

输入框清空按钮、`Esc` 清空、滑块键盘 / 拖动、空状态动作按钮均可直接交互。
完整组件清单、树/表格/菜单/弹窗最小示例、无 pip 安装和版本回退见 [组件手册](docs/components.md)、[接入指南](docs/usage.md) 与 [通用更新器](docs/generic-updater.md)。

## 兼容性

| 环境 | 状态 |
| --- | --- |
| Windows · Maya 2024 / 2025 | PySide2 / PySide6，沿用宿主绑定；本轮未在真实 Maya 中执行 |
| 独立 Python 桌面应用 | PySide2 / PySide6；Windows、Linux；Windows + PySide6 6.8.3 已实测 |
| Blender / 其他 DCC | Blender 无 Qt 时可用独立更新查询；原生 bpy UI 不是 Qt 控件，需独立伴生窗口并自行适配事件循环 |

Liquid 主题为应用内光学模拟，不采集桌面或宿主视口，也不使用 Apple 原生 API。NumPy 可选，缺失时自动回退。

## 真实效果与验证

- Windows 11 · Python 3.13.15 · PySide6 6.8.3 · Qt offscreen：100 项单元测试全部通过。
- 独立 smoke：3 套主题 × 3 种响应式宽度、4 个交互页、搜索筛选、标签页 / 树 / 表格 / 分割器 / 省略文本、原生圆角菜单与弹窗继承/销毁全部通过；未设置 QApplication 全局 QSS。
- 5,000 行表格 / 列表滚动与 20 轮弹窗创建销毁基准（100% / 125% / 150% `QT_SCALE_FACTOR`）：表格滚动 p95 6.62–10.31ms，列表滚动 p95 4.93–6.29ms，弹窗创建销毁 p95 12.52–13.89ms，进程 RSS 稳定（变化 -0.2 至 +1.5 MiB），停止后 0 个活动动画。
- 压力事件循环基准：p95 19.56ms、最大 27.26ms、停止后 0 个活动动画；详见 [验证记录](docs/validation.md)。

## 最近更新

| 版本 | 主要变化 |
| --- | --- |
| **1.8.0** | 新增 `GlassMenu`、`GlassDialog`、`confirm_dialog` / `message_dialog`、`attach_tooltip`、`GlassSplitter`、`ElidedLabel`；补齐标签页 / 树 / 表格 / 菜单 / Tooltip 状态与文档；修复扁平主题开关与分段器轨道对比度；新增 5,000 行数据视图与弹窗销毁基准 |
| **1.7.0** | 统一设计令牌；新增搜索框、可视化滑块、空状态、分割器；补全输入 / 列表 / 菜单状态样式；交互演示与三套主题真实截图更新 |
| 1.6.1 | 移除装饰性背景与昼主题；Liquid Glass 聚焦控件局部光学，另保留黛青、藏青纯色扁平主题 |
| 1.6.0 | 通用独立更新器，正式版 / 固定版本、缓存激活与回退；单 Qt 绑定保护 |
| 1.5.4 | 柔化背景与卡片材质，优化选区、开关、禁用状态和悬停按压 |
| 1.5.2 | 修复切页黑边及 Qt6 重绘中断 |

[完整版本记录](CHANGELOG.md) · [更新器验收](docs/generic-updater.md) · [问题反馈](https://github.com/zgy-team/Zgy_UI_Kit/issues) · [开发协作](AGENTS.md)

## 开源许可

[Apache-2.0](LICENSE)：可用于独立工具、商业项目或再分发，保留原许可、版权及声明。
发行包内包含 zgy_ui/LICENSE.txt 和 zgy_ui/NOTICE.txt。
宿主、Qt/PySide 等外部运行时仍受各自许可证约束。
