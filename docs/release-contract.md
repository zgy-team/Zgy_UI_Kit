# 独立组件发布与更新契约

面向 ABC / Hair Ctrl Exporter 等嵌入式 Maya 工具。仓库公开后，更新不需要 GitHub 登录、令牌或 Git 客户端。

## 发布资产

每个兼容的正式 1.x Release（tag `vX.Y.Z`）同时提供：

- `zgy_ui-X.Y.Z.zip`：只含 Git 提交内的 `zgy_ui/` 包，不包含导出工具业务、用户配置或任务。
- `zgy-ui-manifest.json`：UTF-8 JSON，包含 `schema: 1`、`version`、`commit`（完整 Git SHA）、`archive`（精确资产名）、`sha256`（小写十六进制）、`size`（字节数）、`python_min: "3.8"`、`qt: ["PySide2", "PySide6"]`、`api: 1`。实际 ZIP 必须与 SHA256、大小、Git 版本一致。API 1 仅承诺本兼容系列，破坏性 API 变更需要新契约；调用方还要通过自身入口校验。

`GET https://api.github.com/repos/zgy-team/Zgy_UI_Kit/releases/latest` 查询正式 Release，非 main 分支和非 preview。仅接受该仓库完整正式版本和对应资产名；禁止其它来源、任意 URL、超额资源、路径穿越与符号链接。下载通过 HTTPS；SHA256 检测传输/缓存损坏，并不等价于独立代码签名。

## 构建 / 发布

从已测试的干净提交构建（不执行包本身）：

```powershell
python tools/build_release.py --ref <完整提交SHA> --output ./release-dist
```

检查生成的 manifest，测试压缩包内容和兼容性后，将两个文件作为同一 GitHub Release 资产上传。标签指向同一提交，不覆盖已发布的版本资产；修复必须新版本。发布后验证清单、下载 SHA、大小及包版本。正式发布不包含预览视频、历史演示或业务源码。现有 `tools/cache_install.py` 仍支持通过 Git tag 缓存。

## 调用方升级边界

显式点击检查/下载，不随 Maya 启动联网。缓存位于应用目录的独立版本子目录，采用临时下载和原子安装；保持内置包及历史兼容版本，保留所有业务配置及队列。进行导出时不切换。激活/回退均于重启 Maya 后生效，避免已加载 Qt 类在同一进程混用。离线或下载错误不改变当前版本。调用方拒绝不兼容的 API、Python/Qt 或低于其最低组件版本的 Release。
