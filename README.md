<div align="center">

<img src="docs/logo.svg" width="80" alt="Zgy UI Kit">

# Zgy UI Kit

**精致、轻量、跨平台的 PySide 桌面组件库**

统一设计令牌、克制磨砂玻璃材质与细腻动效，让 DCC 工具保持清晰、一致、可访问的界面。

[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.12.6-2E5A6F)](https://github.com/zgy-team/Zgy_UI_Kit/releases)
[![Qt](https://img.shields.io/badge/Qt-PySide2%20%7C%20PySide6-134155)](#兼容性)
[![Python](https://img.shields.io/badge/Python-3.8%2B-618EA5)](#兼容性)

[下载](https://github.com/zgy-team/Zgy_UI_Kit/releases) · [接入指南](docs/usage.md) · [组件手册](docs/components.md) · [架构契约](docs/architecture.md) · [更新记录](CHANGELOG.md)

</div>

## 界面预览

![真实 Qt 组件预览](docs/component-studio.png)

[磨砂玻璃](docs/component-studio.png) · [交互四态](docs/liquid-interaction.png) · [背景图实景](docs/liquid-dark.png) · [光学折射对照](docs/liquid-refraction.png) · [黛青扁平](docs/component-flat.png) · [藏青扁平](docs/component-heritage.png) · [树 / 表格 / 标签页 / 分割器](docs/component-overlays-data.png) · [菜单](docs/component-menu.png) · [弹窗](docs/component-dialog.png)

以上预览全部来自同一套真实 Qt 控件渲染：主题只改变色彩与材质，不改变布局尺寸。

## 功能与目标

- [x] 单一设计令牌源：字体、字号、间距、圆角、控件高度、状态与动效时长
- [x] 一套克制现代磨砂玻璃主题（平滑模糊 + 中性暗雾面 + 微颗粒肌理 + 极细 1px 发丝边，兼容 `liquid-dark` / `frosted-dark` ID），以及黛青、藏青两套低饱和现代扁平主题；无装饰背景图
- [x] 按钮、输入框、数字输入、下拉框、滑块、复选框、单选框、开关、搜索框、标签页 / 侧栏、卡片 / 分组框、流式换行布局、滚动条、进度条、树 / 列表 / 表格 / 轻量委托、菜单、Tooltip、弹窗、通知、状态徽章、状态栏、空状态、单行省略文本与自动堆叠分割器
- [x] 主题只改变表现，不改变布局：切换主题不引发布局跳动，命中区域保持稳定
- [x] 每个控件保留 Qt 原生键盘、焦点与禁用语义；隐藏或缩减动效时动画立即收敛
- [x] 交互预览、真实 Qt 截图、完整状态矩阵与最小调用示例
- [x] 固定版本、离线缓存、SHA256 校验与离线回退的更新通道
- [x] PySide2 / PySide6 双运行时兼容，不创建额外 QApplication
- [x] 树 / 表格 / 标签页 / 分割器 / 菜单 / 对话框 / Tooltip 的完整状态文档与预览
- [x] 窗口级性能自适应降级（`full` / `reduced` / `minimal`，零后台空转定时器）与 20,000 行虚拟模型基准
- [x] Blender 独立进程伴生窗口适配示例（纯标准库桥接，不假设其原生 `bpy` UI 支持 Qt）
- [ ] 真实物理 100 / 125 / 150% 显示器及真实 Maya 2024 / 2025 宿主窗口集成验收

## 快速开始

在已有 PySide2 或 PySide6 的 Python 环境安装固定版本：

```bash
python -m pip install --no-deps "git+https://github.com/zgy-team/Zgy_UI_Kit.git@v1.12.6"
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
| Windows · Maya 2024–2027 | `mayapy` 已实测：Maya 2024（PySide2 5.15.2.1）、Maya 2025 / 2026（PySide6 6.5.3）108/108 单测 + smoke 通过；Maya 2027（PySide6 6.8.3）smoke 通过；完整 Maya GUI 交互停靠面板待验收 |
| 独立 Python 桌面应用 | PySide2 / PySide6；Windows、Linux；Windows + PySide6 6.8.3 已实测 |
| Blender / 其他 DCC | 原生 `bpy` 面板非 Qt；提供纯标准库 IPC 伴生窗口示例（[Blender 适配](docs/blender-host.md)）与离线更新查询 |

Liquid 主题为应用内光学模拟，不采集桌面或宿主视口，也不使用 Apple 原生 API。NumPy 可选，缺失时自动回退。

## 真实效果与验证

- Windows 11 · 多运行时实测（Qt offscreen）：独立 Python 3.13.15（PySide6 6.8.3）、**Maya 2024 `mayapy`（PySide2 5.15.2.1）**、**Maya 2025 `mayapy`（PySide6 6.5.3）** 与 **Maya 2026 `mayapy`（PySide6 6.5.3）** 全部 **109 / 109** 单元测试与 `smoke.py` 一次通过（未设置 `QApplication` 全局 QSS）。
- 20,000 行虚拟模型（PySide6 6.8.3）：`QTableView` 默认滚动 p95 18.59ms，`CompactItemDelegate` p95 20.55ms，进程 RSS 54.9 MiB，停止后 0 个活动动画。
- 动效、导航与滚动基准（PySide6 6.8.3）：`bench_motion` max 23.75ms（>25ms 0 次）；`bench_liquid` p95 17.16ms（>25ms 0 次，缓存 1/1/1/1/1/3）；`bench_navigation 330` p95 17.38ms（>25ms 0 次，缓存 7 → 7）；`bench_scroll` p95 28.8ms；详见 [验证记录](docs/validation.md)。

## 最近更新

| 版本 | 主要变化 |
| --- | --- |
| **1.12.6** | 转向克制现代**磨砂玻璃（Frosted Glass）**：去除廉价折射边与亮白高光，改为中性深石墨柔光背景、平滑磨砂 + 2.5% 微颗粒肌理与极细 1px 发丝边；保留全部 API 1 / 主题 ID 兼容，4 套 Qt 运行时 109/109 一次通过 |
| **1.12.5** | 石墨灰 Liquid Glass 重构：中性柔焦形体背景 + 六层玻璃卡片栈与 5 环羽化 12px 真实折射边；全主题强调色与语义色全面降饱和护眼；独立 PySide6 与 Maya 2024–2026 全通过 109/109 单测 |
| **1.12.4** | 新增内置柔和模糊环境光场 `ambient_backdrop()`，并将按钮、下拉框与卡片升级为晶莹剔透的半透折射玻璃质感（`demo.py` 与 Studio 同步接入）；109 项单测在 PySide6 与 Maya 2024 / 2025 全通过 |
| **1.12.3** | 修正暗色背景图上的 Liquid Glass 光学：用保对比度乘性透射提亮替代常白雾底、两段平滑模糊、消除折射控件双边框与过暗凹槽、输入框改为半透暗晶，让暗背景下的玻璃真正清透自然 |
| **1.12.2** | 全面去灰雾与按钮质感重制：修复 `min-height` `pxpx` 失效缺陷并统一 `33px` 等高建筑级圆角（`7px`），重塑宝石主按钮 / 顶光键帽次按钮 / 暗晶 `LiquidButton` / 纯白珠感开关 / 纤细 `8px` 进度条，并完成 Maya 2024–2027 `mayapy` 跨版本实测 |
| **1.12.1** | 新增窄屏响应式流式换行布局 `FlowLayout` 与 `GlassSplitter(stack_below=...)` 自动垂直堆叠；补齐 `QTreeView::branch:selected:!active` 失焦分支底色与 `QTabBar QToolButton` 溢出箭头样式；紧凑玻璃栏角部高光随高度自适应缩放 |
| **1.12.0** | 升级 Liquid Glass 动态指针追踪晶体高光、对侧内折射焦散与悬停微弹性（零布局偏移、零透镜重建）；统一 `LiquidButton` 仅键盘焦点框；新增真实 Qt 四态交互图 |
| **1.11.0** | 第一性原理重构 Liquid Glass 物理晶体光学：凸超椭圆斯涅尔折射（n=1.68）、中性黑曜石烟晶卡片、135°/315° 对角双菲涅耳锐利高光、1.5–3px 内全反射厚度边与刷新光学折射对照图 |
| **1.10.0** | 重调黛青 / 藏青两套纯扁平配色；补齐 `QRadioButton` / `QGroupBox` / `QTextEdit` / `QStatusBar` / `StatusBadge` / `CompactItemDelegate`、演示画质控制与 CI 回归 |
| **1.9.0** | 新增窗口级性能自适应降级（`zgy_ui.performance`，零空转定时器）；新增 Blender 独立伴生窗口适配示例与架构契约文档；统一 `zgy_ui` 惰性公开入口并清理无用旧代码；新增 20,000 行虚拟模型压测 |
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
