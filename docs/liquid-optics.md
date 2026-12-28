# Liquid 光学材质设计与验证（1.3.0 候选）

## 设计边界

参考 Apple [Meet Liquid Glass](https://developer.apple.com/videos/play/wwdc2025/219/) 与 [Materials](https://developer.apple.com/design/human-interface-guidelines/materials)：玻璃主要为导航和浮动交互层服务，折射、反射和弹性反馈配合内容可读性，而不是把全部文本置于高透明背景下。

本实现不使用 Apple 原生框架、私有 API、商标图标或操作系统桌面捕捉。是独立的 Python / Qt 光学材质模拟，在 Maya Widgets 中无需建立第二个 OpenGL/QML 上下文。

## 实现

- 可选 NumPy 加速；Maya 2024 实际安装已具备 NumPy 2.2.6，缺失时返回正常静态玻璃回退。
- 通过圆角矩形 signed distance 和法线求解边沿折射位移，位移在中部自然衰减；对同一应用纹理进行双线性采样。参考 [Qt QImage](https://doc.qt.io/qt-6/qimage.html) 的像素缓冲接口。
- 方向性镜面反射与轻微色散只作用于边缘，避免统一白色描边。标签是 Qt 原生绘制，不被扭曲。
- 用同一根窗口的纹理坐标采样、固定端点预生成光学纹理，组件按几何/主题/背景版本缓存。不从 Maya 视口、其它窗口或桌面读取内容。
- 缓存像素上限；窗口拖动缩放时复用以前纹理，停止 120ms 后重建。没有持续后台 blur/shader timer。
- 分段滑动有小幅弹性伸展、胶囊按钮按压形变与指针附近光泽、开关光学滑块在预计算端点之间移动。支持缩减动效和每窗口6个活动动画预算。
- 透明层不适合所有内容表单，因此 Frost 保留用于正文卡片；现有三个主题 ID / 索引不变，新主题 appended 为 liquid-dark、liquid-light。

## 使用

运行 liquid_demo.py。业务项目可调用 set_liquid_backdrop(root, QImage) 显式传入自己的安全内容纹理，随后使用 LiquidSurface、LiquidButton、LiquidSwitch、LiquidSegments。移动背景不会自动捕获或持续渲染，应用需显式提交新纹理。

## 本轮验证

- Linux Python 3.12、Qt 6.8.3、NumPy 2.3.5 离屏。
- 22 项测试 ×3 = 66 次执行全部通过，包括实际像素差、边沿位移与零位移对照、可选 NumPy 回退、端点缓存不在运动中生成、Resize debounce、关闭动效与剩余控件回归。
- 独立 demo 5 主题×3 尺寸，3轮通过。
- 三轮最终 Liquid 控件事件循环基准：16ms PreciseTimer，每190ms交互，p95 16.74/16.71/16.99ms，最大间隔19.61/19.38/17.91ms，超过25ms次数均为0，停止后活动动画均为0。
- 背景、按钮、开关左右端点纹理各生成一次，3段选择纹理只生成3次；12次切换复用预生成端点。首次完整独立演示渲染含字体与原创画面生成约0.97–1.10s。该计时是本地离屏事件循环，不是 Maya 视口FPS。
- 视频为6.17秒、940×680、30fps实际Qt录制，静音H.264；光学对比图左右相同背景，相同高光，唯一区别为透镜空间位移。
- Windows Maya 2024 actual PySide2 5.15.2.1 / NumPy 2.2.6: initial native QImage buffer crash fixed by using Qt-owned storage. 23 tests x 3, smoke x 3, 10 independent cold artwork processes all passed. See validation.md.
