# 下拉菜单原生圆角修复（1.5.1）

在 Maya / Windows 中，仅将 QListView viewport 绘制为透明圆角并不能保证底层 Qt 私有弹窗具有同样形状：系统仍可能显示矩形黑色底面。1.5.1 将视觉轮廓与原生窗口区域同步；在 Windows 上通过 QWidget mask 设置真实 HWND region，尽可能关闭系统矩形阴影，不改变原生 Qt 弹出行为、选择、键盘、滚动或无 NumPy 回退。

- 圆角以弹窗、实际列表布局和宿主像素尺寸计算，兼顾 Qt6 的 2px 私有容器边距以及原生滚动条。
- Windows Qt 在首次 showPopup 的内部布局过程中可能重置遮罩。完成弹出后对比实际 mask，并在布局变化后合并一次校验；没有常驻定时器或每帧重建。
- 自定义 view 恢复原始窗口属性；不修改主窗口、全局 QSS 或桌面。
- Qt6 可忽略 NoDropShadowWindowHint；外角由实际原生区域排除，而非依赖提示或透明像素。

验收：旧 1.5.0 新增两个断言 2/2 失败（未设置实际弹窗 region）；新版本加入原生轮廓、重复开关、长列表键盘、主题变化及自定义 view 回退测试。Windows Maya2024、2025 进一步运行 `python -m tools.verify_popup_native`（Qt windows platform，测试窗口禁止上屏），通过 GetWindowRgn / PtInRegion 检验真正的 HWND 投影范围、四角排除及中心命中。独立运行时验证不等于真实 Maya 主窗口截图，实机刷新后仍需用户视觉验收。

### Windows 验收结果（2026-12-28）

- Maya2024 / Qt5、Maya2025 / Qt6：38 项完整测试各三轮通过；补充自定义 view 销毁保护后，最终源码各 38/38 复验通过。5 主题 × 3 响应式尺寸 smoke 通过。
- 两版 Windows 原生平台禁止上屏运行，每版 4 种主题/尺寸，GetWindowRgn 返回复杂区域（3），四角排除，中心命中。原版本没有原生遮罩；修复过程中还发现 Windows Qt 在 showPopup 中重置遮罩，最终通过实际 region 比对修复。
- 此次未对用户生产 Maya 主窗口进行截图或操作。
