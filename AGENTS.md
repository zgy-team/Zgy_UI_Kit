# Zgy UI Kit 开发协作指南

## 定位
独立的 PySide 界面组件库，不承担任何 Maya 工具的导出、数据写入或业务逻辑。保留 zgy_ui 公共导入路径，禁止把 Maya/某个插件的模型和配置写入通用组件。

## 多平台与多设备
- Windows 与 Linux、Qt5/PySide2 与 Qt6/PySide6；优先宿主已选择的绑定，不创建额外 QApplication。
- 路径使用 pathlib，资源随 Python 包发布。不得把特定工作盘、用户名、令牌或本地配置写入源码。
- 多设备开发从 main 最新提交开始，保留协作者改动；禁止 force-push；功能提交及版本号、CHANGELOG 同步。
- 公开 GitHub Release 通过固定版本和 SHA256 清单提供独立组件 ZIP；禁止运行时自动联网执行、覆盖正式资产或写入令牌。发布契约见 docs/release-contract.md。

## UI 与动效
- 主题与状态色来自 tokens，局部根节点样式，禁止 QApplication 全局 QSS。
- 逻辑状态和视觉状态分离。鼠标、键盘、禁用与焦点行为保持 Qt 原生语义。
- 动效可取消、重定向、隐藏后停止、缩减动效为零时立即生效；每窗口预算最多6个自定义动画。Liquid 材质用应用提供的纹理，只在场景纹理/尺寸/主题更新时计算光学缓存；禁止逐帧全窗口 capture/refract。
- 玻璃光场只在主题和尺寸变化时更新，面板纹理必须缓存并在隐藏时释放。禁止在每帧调用全窗 setStyleSheet、刷新整个 Maya、实时模糊、全窗截图或忙等。
- 用统一布局和可访问控件；目录/配色/theme ID 维持兼容。新增可复用组件要有 demo 和测试。
- 运行 tests、smoke、benchmark；真实 Maya 没有执行不可声称通过。报告具体平台、Qt 版本、测试次数及不通过项。
- README 面向普通用户；详细工程验证放 docs/validation.md；功能变更更新 CHANGELOG。
