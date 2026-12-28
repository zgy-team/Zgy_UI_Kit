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