# 通用更新器与宿主接入（API 1）

UI Kit 是 **独立 Python / PySide UI 组件库**，不是 Maya 插件。更新器 `zgy_ui/update.py` 只使用 Python 标准库，可以独立复制为宿主的可信启动器；查版本、下载、缓存和回退均不依赖 Maya、Blender、Qt、Git 客户端或 GitHub 登录。运行 UI 才需要支持的 PySide2 / PySide6。它不实现 Blender 的 bpy 原生面板控件。

## 如何选择宿主与通道

| 场景 | 更新器 | UI 渲染 |
| --- | --- | --- |
| 独立 Python / PySide 工具 | 支持 | 单一 PySide2 或 PySide6 |
| Maya 2024 / 2025 等 Qt 宿主 | 支持；可用外部 Python 为目标解释器下载 | PySide2 / PySide6，宿主已有 QApplication；不能混用绑定 |
| Blender 自带 Python / bpy | 可查版本；无 Qt 时启动器安全跳过 | 不等于原生 bpy UI；可通过进程外的 Python + PySide 伴随工具使用 |
| PyQt、无 PySide 的进程 | 可查版本；可为另一个明确指定的 PySide 目标缓存 | 不加载、不替换现有 Qt |
| 其他 DCC / 普通桌面工具 | 同一更新通道；宿主负责启动/UIs | 仅在实际验证兼容的 Python + PySide 环境使用 |

- **stable**：GitHub 正式 Release latest，自动排除 draft / prerelease。
- **pinned**：显式 `--version 1.6.0`，只查该正式 release tag；可追加 `--commit <完整SHA>` 校验 manifest 的提交声明。不会切换到 main、预览版本或其他仓库。
- 本地：每个应用自主指定独立缓存目录；检查、暂存、激活、回退互相分离。网络不可用、版本不兼容或验证失败时不更改已激活的版本，现有缓存离线可用。

## 先复制可信启动器

从已确认的 UI Kit 固定版本源码或随宿主发布的包中，复制 `zgy_ui/update.py` 至宿主自己的启动目录（例如 `kit_bootstrap.py`）。不需要先安装 PySide。这个文件不从网络静默更新自身，也不执行下载的包。保持宿主启动器和被选择的 UI 版本独立。

无 Qt 的解释器可以纯查询：

```powershell
python -B kit_bootstrap.py host
python -B kit_bootstrap.py check
```

为一个明确指定的目标下载（这里的 Python 3.11 / PySide6 是**目标宿主**，不要求下载器本身安装 Qt）：

```powershell
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 --current 1.5.4 check
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 stage --version 1.6.0
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 list
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 --current 1.5.4 activate --version 1.6.0 --sha256 <list返回的完整摘要>
```

显式一键 `install` 等价于查询、下载验证、暂存并激活，效果在下次启动：

```powershell
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 --current 1.5.4 install
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 status
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 rollback
# 清除 active，使用宿主随包提供的可信内置版本
python -B kit_bootstrap.py --cache "./ui-cache" --qt PySide6 --python 3.11 rollback --builtin
```

`list/status/activate/rollback/select` 不联网；`stage(candidate)` 对已验证的同一缓存身份也不联网。未指定 `--qt` 时自动检测；无 Qt 时只允许元数据查询和安全跳过 UI，不能意外安装到未知目标。明确指定 Qt/Python 可以为另一个宿主准备缓存，启动时再以真实解释器二次核对。命令返回 JSON，失败退出码非零；应用可在自己的日志面板展示错误。版本目录和激活指针不包含业务配置，回退不删除已存在的版本。

## Python API：显式剪裁宿主责任

```python
# 仅示范更新管理，不在当前进程从缓存热导入 UI。
from zgy_ui import update

store = update.Store("./ui-cache", "PySide6", py="3.11", current_version="1.5.4")
candidate = update.check_release("PySide6", version="1.6.0", py="3.11")
identity = store.stage(candidate)  # 下载 + 验证，未激活
store.activate(identity)          # 用户主动选择，下次进程启动使用
# store.rollback()               # 已验证上一版；或 builtin=True
```

生产工具的 UI 应自行控制“检查、下载、启用并重启”三个入口；当作业队列运行时不要激活。更新器不接管宿主业务状态，不替用户重启、不替用户选择 cache 路径。

### 进程启动、不可变缓存与 PySide 绑定

- 必须在导入任何 `zgy_ui` 模块之前，用独立可信启动器解析缓存；普通 `from zgy_ui import update` 已加载 UI 包的入口，不可用于切换当前进程。
- 启动目标解释器前显式设置 `-B` 或 `PYTHONDONTWRITEBYTECODE=1`。缓存中的非清单文件（包括未经校验的 `__pycache__/*.pyc`）会被拒绝；启动器不会偷偷改变全局 `sys.dont_write_bytecode` 或删文件。
- `prepare_startup()` 对已导入 UI、未禁止 bytecode 的可选缓存明确拒绝，防止热替换和二次启动失效；`startup_selection()` 只返回离线选择与原因，不加载 UI。真实 Qt/Python 不匹配时返回 `source:none`。
- 已加载 PySide2 或 PySide6 的任意模块（包括仅 QtCore）固定该绑定；两种 PySide 混用或检测到 PyQt 时明确拒绝。尚未加载时按原有 PySide2 优先，只有可检测 PySide6 才选 6。安装 Qt 库或创建 QApplication 不是更新器职责。

独立伴随程序可参考 [examples/portable_host.py](../examples/portable_host.py)。例如：

```powershell
python -B examples/portable_host.py --updater "./kit_bootstrap.py" --cache "./ui-cache" --builtin "./zgy_ui" --probe
```

移除 `--probe` 可在有 PySide 的独立 Python 启动简单示例。Maya 或其他 Qt DCC 的实际工具应采用其自己的 GUI 实例与加载协议；不要在宿主已有 GUI 时再创建 QApplication。Blender 原生 bpy 面板不调用这段 Qt 示例。

## 与 ABC 现有更新机制兼容

缓存的数据结构继续使用 `<version>-<sha256>/manifest.json`、`archive.zip`、`zgy_ui/` 与 `activation.json` 的 `active/previous` 身份。旧 ABC loader 不需要改动即可使用 API1 release；新宿主若明确复用 ABC 缓存，传入 **实际 .ui-kit-cache 目录本身**，而不是工程根目录。建议每个宿主保有独立缓存，迁移时只允许一个 updater 管理该目录，不要让新旧两个进程同时改一个指针。通用 updater 使用操作系统文件锁串行化自己的发布/指针操作，不阻塞运行中的 UI，不覆盖已存在的正式版本。

## 安全及验证边界

- 仅允许固定 GitHub 仓库的 HTTPS API、正式 tag 对应的 manifest/ZIP，以及这些固定资产的签名 CDN 重定向。拒绝跨仓库、跨 tag、API/资产互跳、用户信息、非 HTTPS 地址。
- 仅第一次 REST 查询确认为限流/网络暂时不可用时，才使用公开 manifest 下载入口。latest 必须先绑定具体 tag 才允许 CDN；pinned 只允许指定 tag 的 manifest。任何版本、提交、兼容性、SHA256、资产 digest、TLS/路径校验失败不触发降级下载。备用 manifest 不具有 REST API 的 draft/digest 元数据；只能通过精确正式 tag 格式、公开资产地址、manifest/ZIP 校验。不是可独立验证公钥签名。
- SHA256、文件/解压大小、路径穿越、大小写冲突、Windows 保留名、重解析点/符号链接、非普通文件、非 UI 包、API1 必需接口与版本一致性均校验。Python AST 以目标 minor 与验证器 minor 的较小者预检；manifest 声明和语法预检不是对目标宿主运行时的完整验证，新语法需兼容验证器并在目标环境实测。下载阶段不 import 所下载的 Python。
- 只在宿主控制的专用缓存目录内暂存、验证及原子选择版本；目录自身必须由宿主独占管理，不作为不可信第三方共享可写目录。若 active 损坏，启动器返回可用可信内置包或 no-op；不静默重写指针、不覆盖业务数据、不删除旧版本。
- 发布端仍只需 API1 的两个固定资产；不需要为 Blender、Maya 分别发布 ZIP。宿主兼容性由实际 Python/Qt 决定。

## 首轮验收记录

- 标准 Python 3.13：31 项更新器专项测试通过（绑定探测一致性、目标 AST、固定提交、恶意 ZIP、限流路径、缓存篡改、离线清单、锁与回退、双次启动等）。
- Windows Maya2024（Python 3.10 / PySide2）与 Maya2025（Python 3.11 / PySide6）：隔离 mayapy 下旧基线 + 新专项测试各 75 项通过，每个绑定 5 主题 × 3 尺寸 smoke 通过。真实 v1.6.0 缓存每个绑定均两次独立进程启动并验证版本。
- 实际公开 v1.5.4 固定 commit 与 stable v1.6.0 资产下载、激活、离线回退；注入首次 REST 限流后走实际公开 pinned/latest manifest 和 ZIP，均通过。ABC 1.9.19 旧缓存格式顺序互认、候选包的新增模块通过旧验证器。没有修改用户正式安装或队列。
- Blender 5.2.0 LTS（Python 3.13.13）真实隔离 background/factory-startup：无 PySide，UI 安全跳过；固定 v1.6.0 元数据在线查询通过。未实现或测试 Blender bpy 原生面板、其他 DCC 的真实 GUI、Windows 之外宿主的实机行为；需要各宿主接入验收。

## 验收记录（1.6.0）

- Windows Maya 2024 / PySide2、Maya 2025 / PySide6：合并当前视觉基线后，每个运行时 85 项 × 3 轮；5 主题 × 3 尺寸 smoke。
- 独立 Python 3.13 与 Linux x86_64 Python 3.12.16（均无宿主 GUI 依赖）：31 项更新器专项通过，包含 POSIX/Windows 缓存锁、破坏检测、严格重定向、固定版本、回退与重复启动。
- 真实 GitHub 1.5.3/1.5.4 稳定/固定版本，以及注入 REST 限流后的真实公开备用资产下载、激活、回退均通过；旧 ABC 1.9.19 兼容缓存顺序互认。
- 实际 Blender 5.2 background/factory-startup：无 PySide，版本查询通过，启动安全跳过 UI；未声称支持 Blender 原生 bpy 面板。
- CI 新增 Windows/Linux 无 Qt 的 Python 3.8/3.12 独立更新器矩阵。
- ABC 1.9.19 使用 1.6.0 候选缓存激活，双 Qt 原八页布局与 192 帧切页边缘通过；真实生产 Maya GUI/场景不在隔离验证范围。
