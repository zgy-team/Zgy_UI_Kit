# 1.6.1 主题收敛验证

- Windows Maya 2024 Qt5 与 Maya 2025 Qt6：各 85 项完整单测通过。
- 默认背景 16×16 纯色缓存逐像素验证；无装饰丝带、光斑或噪点。两种扁平主题卡片不构建材质纹理。
- 保留显式应用自有图像折射测试、原生下拉框区域裁切、缩放、微交互和减少动效。
- Workflow Studio 真实双 Qt 隔离工作台：3 套主题、单主窗口、日志折叠、草稿保存恢复、拖放和精确模型选择验证。未操作用户生产 Maya 窗口。

---

# 验证记录

## 1.1.0

### 独立 Qt 验证

基线为组织仓库初始提交 79016b1。Linux / Python 3.12 / PySide6 6.8.3，Qt offscreen；无生产 Maya 场景。

- 13 项单元与组件测试 × 3 轮全部通过（39 次）。包含重定向、隐藏与禁用停止、缩减动效、真实进度、开关键盘、折叠状态保留、通知关闭、重复导航、点击一次、动画预算与固定版本缓存的离线复用。
- 独立 demo 3 套主题 × 3 种尺寸，连续 3 轮通过。
- 通用 wheel 构建成功（没有绑定 PySide 或 Maya 到包必需依赖）。
- 预览：真实 Qt 截图及 80 帧录制动效，不是设计稿或模拟 UI。

### 性能基准

tools/bench_motion.py：780 × 650 窗口内 16 个开关、4 个进度条与 6 页导航，每 65ms 同时改变状态，16ms PreciseTimer 观察事件循环。总运行约 2.2 秒，停止后等待 300ms。以下是事件循环定时器间隔，而不是视口 FPS 或逐帧绘制耗时。

| 轮次 | 预算前 p95 | 12 动画预算后 p95 | 预算后 median | 预算后 >25ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 23.69ms | 16.76ms | 16.04ms | 0 |
| 2 | 26.16ms | 17.36ms | 16.03ms | 0 |
| 3 | 25.17ms | 16.76ms | 15.98ms | 1 |

所有轮次停止后活动动画数量为 0。超出动画预算的状态即时生效，不丢弃业务值或延迟真实进度。

### 边界

Windows Maya 真实窗口、生产项目加载、用户实际显卡/视口负载不使用以上数据代替实测。代码兼容目标为 PySide2/PySide6；CI 三平台配置独立验证。此记录不声称生产 Maya 场景已经验收。

### Windows / Maya 2024 actual PySide2 verification
- Runtime: installed Maya 2024 mayapy, Python 3.10.8, Qt 5.15.2 PySide2, offscreen. No production scene or Maya main-window interaction.
- 13 runtime/cache tests x 3 passes (3.945s / 4.032s / 3.959s). Initial test-harness compatibility corrections: Qt5 QEventLoop in place of unavailable QTest.qWait; rename the temporary Git fixture rather than deleting read-only object files on Windows.
- Standalone demo smoke: passed. Stress benchmark (same 20-control + navigation workload): p95 16.81 / 17.97 / 18.39 ms; max 21.05 / 20.50 / 20.27 ms; zero intervals above 25ms, zero animations left running after completion in all three runs.
- This is real installed PySide2, isolated from production Maya scenes. Full host UI integration remains a separate check.

## 1.2.0 Frost 视觉候选（未发布）

- 旧 1.1.0 的均匀轮廓线、侧栏选中竖线与切页细线移除。统一光场由程序生成，根节点缓存原图和低分辨率模糊图，面板按自身坐标采样。材质反射、磨砂颗粒与弱边缘只生成在面板静态纹理；不捕获桌面或 Maya 视口。
- 16 项 Linux Python 3.12 / PySide6 6.8.3 离屏测试连续 3 轮全部通过，含缓存复用、不同位置共享同一光场、主题/尺寸失效、隐藏释放、页面显现层收敛。独立 demo 三主题×三窗宽，三轮通过。
- 正常交互基准（每180ms 单个开关/进度变化，隔三次切页），16ms 事件循环定时器 p95 16.75 / 16.76 / 16.76ms，最大间隔 17.54 / 22.60 / 18.33ms，三轮 >25ms 均为 0；根光场及侧栏材质各生成一次，停止后活动动画为零。
- 极端同时更新 16 开关、4 进度条和切页（每65ms）三轮 p95 16.84 / 17.17 / 27.59ms，第三轮有抖动，不能宣称极端负载恒定60fps。预算6、过载即跳过全页显现。
- 视觉素材为真实 Qt 840×650、30fps、5.8秒无声 H.264 MP4 以及原生 PNG；不使用 GIF 调色板模拟。实际 Maya PySide2 1.2 版生产界面仍待验证，当前发布版保持 1.1.0。


### Windows / Maya 2024 verification for Frost v1.2.0
- Installed Maya 2024 mayapy Python 3.10.8 / Qt 5.15.2 PySide2, offscreen, no production scene. 16 tests x 3 rounds passed (5.075s / 5.048s / 5.192s); 3 themes x 3 window sizes demo passed all three rounds.
- Normal interaction workload p95 16.71 / 16.71 / 16.70 ms, max intervals 18.62 / 17.27 / 19.09 ms. Stress workload p95 18.21 ms, max 20.87 ms, zero intervals >25 ms, idle_running=0. Backdrop and rail material each built once during each run.
- These measurements are real installed PySide2 in a standalone offscreen test, not production scene or Maya viewport FPS.

## 1.3.0 Liquid optical preview
- Original Linux / Python 3.12 / PySide6 6.8.3 / NumPy 2.3.5 candidate: 22 tests x 3 passed; five themes x three sizes passed three rounds. See liquid-optics.md for original benchmark and capture details.
- Windows Maya 2024 mayapy Python 3.10.8 / PySide2 5.15.2.1 / NumPy 2.2.6: initial 22 tests and smoke passed, but cold demo benchmark intermittently crashed with native access violation at QImage wrapping a temporary bytes buffer (liquid_demo.py:48). Replaced both artwork and lens render with Qt-owned RGBA storage via writable bits; tested pixel independence after source mutation/deletion.
- Corrected revision: 23 tests x 3 = 69 passes (6.100s / 6.068s / 6.291s); five themes x three dimensions smoke passed three rounds. Ten independent cold processes rendered both dark/light artwork, 10/10 exit 0. Liquid benchmark p95 16.77 / 16.96 / 16.89 ms; max 17.39 / 19.37 / 20.75 ms; zero intervals >25ms and zero idle animations. Initial complete demo 623.7 / 637.9 / 660.9 ms. No repeated lens regeneration on 11 retargets (one backdrop, track, each switch endpoint and button; three segment endpoints).
- Scope: real installed Qt5 in standalone offscreen process, not production Maya main window, viewport or export scene. GitHub CI result pending. No runtime network access required.

## 1.4.0 动态导航与玻璃选择器
完整实测见 [导航验收](navigation.md)。Maya2024 Qt5 30项×3通过，Maya2025 Qt6 30项通过；ABC Qt5 194项×3与适配器通过，Qt6适配器与布局通过。330/544/760px导航基准p95 16.82/16.80/16.74ms，缓存7→7，零空闲动效。真实Maya主窗口/停靠及生产场景未验。

## 1.5.0 光学材质与微交互
详见 [微交互验收](interaction.md)。Qt5 36项×3，Qt6 36项；ABC Qt5 194项×3与Qt6适配及布局通过。实际ABC鼠标与按压3轮p95约16.9ms，缓存7→7，空闲动效0。真实主窗口与生产场景未验。
