<div align="center">

<img src="docs/logo.svg" width="88" alt="Zgy UI Kit">

# Zgy UI Kit

**轻量、精致、可复用的 PySide 桌面界面组件库**

面向 Maya 工具、动画制作工作流与独立 Python 桌面应用。

[![Version](https://img.shields.io/badge/version-1.5.3-2E5A6F)](https://github.com/zgy-team/Zgy_UI_Kit/releases)
[![Qt](https://img.shields.io/badge/Qt-PySide2%20%7C%20PySide6-134155)](#兼容性)
[![Python](https://img.shields.io/badge/Python-3.8%2B-618EA5)](#兼容性)

[界面预览](#界面预览) · [快速开始](#快速开始) · [组件](#组件) · [在线安装](#在线安装与离线加载) · [更新记录](CHANGELOG.md)

</div>

---

## 关于

Zgy UI Kit 是一套独立于业务逻辑的 Qt UI 模块。用统一的主题、组件和轻量交互动效构建现代化桌面工具，不需要为每个 Maya 插件重新设计一套界面。

- **现代视觉**：同一坐标光场的磨砂玻璃、精确的黛青山色阶、暗色 / 亮色 / 国风主题，并提供可选 Liquid 深浅光学材质。
- **自适应导航**：宽屏侧栏、紧凑图标栏、窄屏横向标签条，选中胶囊跨页滑动；超长标签组可横移并自动露出当前项。
- **细腻动效**：按钮、导航、开关、进度、折叠、通知；支持全窗口缩减动效。
- **宿主友好**：只使用现有的 Qt 绑定，局部样式不影响 Maya 主窗口，业务控件无需重新创建。
- **独立依赖**：固定版本安装、本地缓存、断网可用，多个工具可共享组件库。

## 界面预览

| 黛青山 · 夜 | 黛青山 · 昼 |
| :---: | :---: |
| ![深色主题](docs/preview-dark.png) | ![浅色主题](docs/preview-light.png) |

[观看高清 Qt 动效演示（MP4）](docs/motion-preview.mp4)

> 预览由独立 Qt 组件演示实际渲染。黛青山主题基于原始 50–950 色阶；国风藏青同样可在运行时切换。

## 光学质感与微交互

| Liquid · 夜 | Liquid · 昼 |
| :---: | :---: |
| <img src="docs/ABC_Liquid_1_9_17_Dark.png" width="310" alt="Liquid dark"> | <img src="docs/ABC_Liquid_1_9_17_Light.png" width="230" alt="Liquid light"> |

[查看真实悬停、按压及回弹（MP4）](docs/ABC_Liquid_1_9_17_Feedback.mp4) · [静止/悬停/按压对照](docs/ABC_Liquid_1_9_17_Interaction.png) · [验证记录](docs/interaction.md)

1.5.0 的 InteractionState 统一按钮、导航、复选框、选择器微交互；玻璃表面和反光跟随实际鼠标，命中区与文字保持稳定。GlassCheckBox 保留原生 QCheckBox API。该预览为 Maya2024 Qt5 独立运行与合成数据。

## 动态导航与玻璃选择器

1.5.2 消除切页时的全页暗色遮罩和宿主残留边框，改为稳定背景、原导航滑动与局部顶部光晕。详见 [切页逐帧验证](docs/page-transition.md)。

1.5.3 优化长页面滚动：滚动期间复用已生成的玻璃材质，停稳后恢复精确折射；原生文本、输入和选择不受影响。详见 [滚动性能验证](docs/scroll-material.md)。

1.5.1 修复 Windows 下拉菜单圆角外的黑色矩形底面，使用原生窗口区域剪裁，并保留 Qt 的鼠标、键盘与模型行为。详见 [下拉菜单验证](docs/popup-window.md)。

| 330px 横向标签 | 544px 图标侧栏 |
| :---: | :---: |
| <img src="docs/ABC_Liquid_Narrow.png" width="230" alt="窄屏标签导航"> | <img src="docs/ABC_Liquid_Rail.png" width="340" alt="图标侧栏导航"> |

[查看真实切换动效（MP4）](docs/ABC_Liquid_Navigation_1_9_16.mp4) · [玻璃选择器](docs/ABC_Liquid_Popup.png) · [技术及验收记录](docs/navigation.md)

截图来自 ABC / Hair Ctrl Exporter 1.9.16 的隔离 Qt5 实际组件，合成业务数据。应用的页面状态与原生 Qt 控件保持独立。

## Liquid 光学材质（实验候选）

| 深色 | 浅色 |
| :---: | :---: |
| ![Liquid dark](docs/liquid-dark.png) | ![Liquid light](docs/liquid-light.png) |

[高清真实动效演示](docs/liquid-motion.mp4) · [像素折射对比](docs/liquid-refraction.png) · [光学渲染与性能](docs/liquid-optics.md)

这是一套独立的跨平台光学模拟，不是 Apple 原生 Liquid Glass API。利用 NumPy 计算圆角透镜边缘法线、像素折射、镜面高光与轻微色散；应用自有背景图作为纹理，不读取桌面或 Maya 视口。冻结尺寸下的端点纹理只生成一次，交互动效复用纹理，拖动调整窗口期间暂时复用原纹理并在停止后重建。无 NumPy 时保留普通玻璃回退。

运行独立原型：`python liquid_demo.py`。按需导入 `LiquidSurface`、`LiquidButton`、`LiquidSwitch`、`LiquidSegments`；主题 ID 为 `liquid-dark`、`liquid-light`，前 3 个旧主题索引不变。1.4.0 新增 LiquidComboBox，兼容 QComboBox 的 model、currentIndexChanged、addItems 等接口；玻璃弹层仅使用应用内部背景，不读取桌面。

## 组件

| 组件 | 用途 |
| :--- | :--- |
| `SidebarPages` | 左侧导航及页面容器，同一组页面和按钮、三种响应式布局、可中途重定向的选中折射胶囊 |
| `GlassCard` | 缓存式磨砂玻璃材质、柔和反射分组卡片 |
| `MotionButton` / `button()` | 悬停、按下、释放的轻量反馈 |
| `AnimatedSwitch` | 可键盘操作的滑动开关 |
| `AnimatedProgressBar` | 视觉填充柔和过渡，真实进度值即时更新 |
| `CollapsiblePanel` | 展开与折叠，保留内部控件及输入 |
| `ToastBar` | 局部通知淡入淡出、自动关闭 |
| `MotionValue` | 自定义可取消、可重定向的标量动画 |
| `LiquidSurface` / `LiquidButton` / `LiquidSwitch` / `LiquidSegments` / `LiquidComboBox` | 可选光学折射与轻量弹性控件 |
| `apply_theme()` / `set_motion_scale()` | 独立窗口主题和缩减动效配置 |

## 快速开始

在已安装 PySide2 或 PySide6 的 Python 环境中运行：

```python
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import SidebarPages, GlassCard, button

# Maya 里直接使用已有 QApplication；不要创建第二个实例。
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
window = QtWidgets.QWidget()
window.setWindowTitle("My Tool")
layout = QtWidgets.QVBoxLayout(window)

pages = SidebarPages()
page = QtWidgets.QWidget()
content = QtWidgets.QVBoxLayout(page)
card = GlassCard("导出任务")
card.content.addWidget(button("开始", lambda: print("开始导出"), "primary"))
content.addWidget(card)
pages.addTab(page, "总览", "overview")
layout.addWidget(pages)
apply_theme(window, "daiqing-dark")
window.resize(760, 600)
window.show()

# 独立应用需运行自己的事件循环；Maya 中不要调用这一行。
# (getattr(app, "exec", None) or app.exec_)()
```

运行完整组件演示：`python demo.py`。

### 在线安装与离线加载

1.5.3 已通过 Windows Maya2024 / Qt5 与 Maya2025 / Qt6 隔离运行时回归。仓库已公开，可从 [正式 Release](https://github.com/zgy-team/Zgy_UI_Kit/releases) 获取固定版本，无需登录或令牌。请勿在 Maya 启动时从 main 下载并执行代码。

嵌入式插件优先使用 Release 的独立组件 ZIP 和 SHA256 清单；无需 Git 或 pip。兼容性、离线缓存、回退及发布约定见 [独立组件更新契约](docs/release-contract.md)。

**方式 A · 常规 Python 环境**

```bash
python -m pip install --no-deps "git+https://github.com/zgy-team/Zgy_UI_Kit.git@v1.5.3"
```

**方式 B · Maya / 不方便使用 pip 的 DCC 工具**

从仓库获取 `tools/cache_install.py`，使用系统 Python 在 Maya 外执行一次：

```powershell
python tools/cache_install.py --cache "D:/MayaTools/_ui_cache" --version 1.5.3
```

安装器会下载指定 tag、验证包版本、记录 Git 提交并保存到独立的 `v1.5.3` 目录。需要锁定不可变源码时额外传入 `--commit <完整提交SHA>`。已有版本不重复下载、不覆盖。Maya 中只需要导入本地缓存：

```python
import sys
sys.path.insert(0, r"D:/MayaTools/_ui_cache/v1.5.3")
import zgy_ui
```

也可参考 `examples/maya_bootstrap.py`，检测已加载版本并拒绝在同一会话混用。升级时安装新的版本目录，再重启宿主切换；旧版本仍可离线回退。无需在每个插件里复制 Qt 本体，也无需在 Maya 主线程执行网络请求。

## 主题与动效

```python
from zgy_ui.theme import apply_theme
from zgy_ui.motion import set_motion_scale

apply_theme(window, "daiqing-dark")   # 黛青山 · 夜
apply_theme(window, "daiqing-light")  # 黛青山 · 昼
apply_theme(window, "heritage")       # 国风 · 藏青

set_motion_scale(window, 0.0)         # 关闭动效
set_motion_scale(window, 0.5)         # 更快、更轻
set_motion_scale(window, 1.0)         # 标准
```

动效采用 Qt 原生动画与局部绘制，使用预生成并缓存的同窗口磨砂光场，不采集桌面、不实时模糊全窗。动画时长通常 85–190ms，支持中断与反向切换；单窗口同时运行的自定义动画最多 6 个，批量更新时超出预算的状态立即生效。隐藏控件、禁用状态及关闭动效时不保留后台动画。

## 兼容性

| 环境 | 支持 |
| :--- | :--- |
| Maya 2024 / Qt 5 | PySide2（宿主提供） |
| Maya 2025+ / Qt 6 | PySide6（宿主提供） |
| 独立 Python 桌面应用 | 选择 PySide2 或 PySide6，按其 Python 版本要求安装 |
| Windows / Linux | Qt 原生组件；无需额外渲染引擎 |

> 兼容目标不等同于所有 Maya 版本的生产场景实机认证。请参阅 [测试与性能](docs/validation.md)；Maya 的 PySide2 与 PySide6 不可在同一进程混用。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python smoke.py
python -m tools.bench_motion
```

离屏 Qt 测试可设置 `QT_QPA_PLATFORM=offscreen`。性能基准用于观察事件循环稳定性，不代表实际 Maya 视口帧率。

- [版本变化](CHANGELOG.md)
- [协作规范](AGENTS.md)
- [问题与建议](https://github.com/zgy-team/Zgy_UI_Kit/issues)

<div align="center">

**ZGY Team · Made for practical animation tools**

</div>
