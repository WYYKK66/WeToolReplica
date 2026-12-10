# 运行、构建与打包步骤

> 平台：Windows 11 x64（已在 Windows 11 10.0.26300 验证）
> 技术栈：Python 3.11+（本机 3.14.7）/ PySide6 6.12.1 / SQLite / PyInstaller 6.22.3；真实微信桥接为 .NET Framework 4.0 C# x86

## 1. 直接运行源码

### 1.1 准备

```powershell
cd "D:\大肥鱼的任务栏\完整复刻2\复刻任务\WeToolReplica"
python --version          # 3.11 以上；本机验证 3.14.7
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

### 1.2 启动

```powershell
python run.py
```

首次启动会在项目根目录创建：

```text
data/
  wetool.db          # SQLite：通讯录、群、成员、消息、任务、日志、KV
  settings.json      # 全局设置 + 每个插件的配置
```

删除 `data/` 后重启即可回到种子数据（48 好友、10 群、示例消息、3 个示例任务）；native 模式连接已登录微信后会自动同步真实群/通讯录，并清理种子行。

### 1.3 真实微信桥接（可选）

```powershell
# 编译 32 位 C# 桥（使用 Windows 自带 .NET Framework 4.0 csc）
powershell -ExecutionPolicy Bypass -File .\bridge\build_bridge.ps1
```

然后在应用“系统设置 → 微信与数据源”中设置：

- 服务模式：`真实微信（32 位 QWeBasic 桥）`；
- 目标应用目录：`D:\大肥鱼的任务栏\完整复刻2\目标任务\防封企业版`；
- 32 位桥接程序：`...\WeToolReplica\bridge\WeToolBridge.exe`。

保存后重启应用：桥接会加载目标目录的 `QWeBasic.dll`、`QApplication` 相关 Qt5 DLL，启动目标 `WeChat\WeChat.exe`。用户需在微信窗口扫码登录；设置页的“真实微信连接测试”可查询状态和发送测试文本。

目标目录必须是 `...\完整复刻2\目标任务\防封企业版`，不是复刻目录下的 `WeToolReplica\目标任务`。新版 `default_target_root()` 会从源码目录、dist 目录和 release 解压目录逐级向上查找 `目标任务\防封企业版`，旧设置里的失效路径会在设置页加载时回退到默认值。

桥接协议为回环 TCP 上的单行 JSON；已接入命令见 `README.md`。登录失败、微信未启动、目标目录缺失都会返回明确错误，不会伪造成功。

### 1.4 快速自检

```powershell
python -m unittest discover -s tests -v
```

预期：22 项测试中 20 项通过、2 项真实桥集成测试默认跳过；`WETOOL_RUN_NATIVE_TESTS=1` 时 native 4 项全部通过。覆盖种子数据、`purge_seed_data` 保留真实行、`upsert_contact` 兼容参数、`upsert_group` 以 wxid 幂等、规则精确/包含/前缀/正则、范围匹配、模板渲染、关键词拆分、每日/间隔调度、消息类型、27 插件加载、UI 导航/搜索/折叠，以及 native 服务未登录 fail-closed 行为。

真实桥集成测试需先构建 `bridge\WeToolBridge.exe`，然后：

```powershell
$env:WETOOL_RUN_NATIVE_TESTS='1'
python -m unittest discover -s tests -v
```

## 2. 构建 Windows 可执行程序

### 2.1 一键构建

```powershell
cd "D:\大肥鱼的任务栏\完整复刻2\复刻任务\WeToolReplica"
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Clean
```

`build.ps1` 做三件事：

1. 检查 `assets/app.ico`，缺失时由 `assets/logo.png` 生成多尺寸图标；
2. 调用 `python -m PyInstaller --noconfirm WeToolReplica.spec`；
3. 输出 `dist\WeToolPro-Replica\WeToolPro-Replica.exe`。

构建产物为 **onedir**（推荐，启动快、便于增量替换插件）：

```text
dist\WeToolPro-Replica\
  WeToolPro-Replica.exe
  _internal\
    app\plugins\...      # 27 个插件源码与 manifest
    assets\...           # 图标/logo
    PySide6\...          # Qt 运行库
  data\                  # 首次运行自动生成
```

### 2.2 构建参数说明

| 位置 | 作用 |
|---|---|
| `WeToolReplica.spec` | PyInstaller 配置；`datas` 打包 `assets` 与 `app/plugins`；`collect_submodules("app")` 收集动态导入 |
| `console=False` | 无控制台窗口；未捕获异常与原生崩溃写入 `data/crash.log` |
| `icon=assets/app.ico` | 程序图标 |
| `upx=True` | 若系统无 UPX，PyInstaller 自动跳过，不影响构建 |
| `excludes` | 排除 tkinter/unittest/pytest，减少体积 |

### 2.3 构建耗时与体积

本机实测：约 45 秒；`dist\WeToolPro-Replica` 约 **118 MB**（PySide6 运行库占主要体积）。如需压缩分发：

```powershell
powershell -ExecutionPolicy Bypass -File .\package.ps1 -SkipBuild
```

输出 `release\WeToolPro-Replica-win64.zip` 与 `release\WeToolPro-Replica-src.zip`。前者不含本地 `data/`，后者不含构建产物与运行数据。

## 3. 打包成安装包/分发

### 3.1 绿色版 zip（已提供）

```powershell
powershell -ExecutionPolicy Bypass -File .\package.ps1
```

或手动：

```powershell
robocopy .\dist\WeToolPro-Replica .\release\stage\WeToolPro-Replica /E /XD .\dist\WeToolPro-Replica\data
Compress-Archive -Path .\release\stage\WeToolPro-Replica `
                 -DestinationPath .\release\WeToolPro-Replica-win64.zip `
                 -CompressionLevel Optimal
```

分发时解压到用户可写目录（例如 `D:\Apps\WeToolPro-Replica`），不要放在 `C:\Program Files` 下直接运行，否则 `data/` 可能无写权限。

### 3.2 安装包（可选，后续）

当前未内置 Inno Setup/NSIS 脚本。需要 MSI/EXE 安装包时：

1. 用 Inno Setup 新建脚本，`[Files]` 指向 `dist\WeToolPro-Replica\*`；
2. `[Icons]` 指向 `{app}\WeToolPro-Replica.exe`；
3. `[Run]` 可选 `{app}\WeToolPro-Replica.exe`；
4. 安装目录选择用户可写路径。

### 3.3 单文件（不推荐）

把 spec 中的 `EXE(... exclude_binaries=True)` 改为 `exclude_binaries=False` 并去掉 `COLLECT` 可生成 onefile；每次启动需解压 PySide6，启动慢 2-4 秒，插件热替换也不方便。当前选择 onedir 是刻意的。

## 4. 运行打包版

```powershell
.\dist\WeToolPro-Replica\WeToolPro-Replica.exe
```

已验证：进程正常启动，窗口标题 `WeTool Pro 复刻版 - 微信社群管理工具`，首次显示 27 个插件/种子数据；连接已登录微信后自动同步为 486 群/1189 联系人，`data/wetool.db` 与 `data/settings.json` 在 exe 同级 `data/` 下生成。

## 5. 配置与数据

### 5.1 全局设置

`data/settings.json`：

```json
{
  "general": {"auto_start": false, "minimize_to_tray": true, "language": "zh_CN"},
  "wechat": {"service_mode": "native", "target_root": "", "bridge_path": "", "bridge_timeout": 25, "version": "2.8.0.121", "auto_launch": false},
  "ui": {"theme": "light", "sidebar_width": 230, "event_interval_seconds": 3.2},
  "plugins": {"WPAcceptNewFriend": {"enabled": true, "running": false, "settings": {...}}}
}
```

- `wechat.service_mode`: `native`（默认，真实微信 QWeBasic 桥）、`mock`（离线模拟）或 `wecore`（ctypes 适配器骨架，需自备 `WeCore.dll`）。
- `ui.theme`: `light` / `dark` / `system`。
- `ui.event_interval_seconds`: Mock 事件间隔，默认 3.2 秒。

### 5.2 插件配置

每个插件在 `settings.json` 的 `plugins.<plugin_id>` 下独立保存；页面“保存配置”写入。新增插件不需要改全局配置结构。

### 5.3 数据备份/重置

```powershell
Copy-Item data\wetool.db data\wetool.db.bak
Remove-Item data\wetool.db, data\settings.json
python run.py
```

## 6. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 启动报 `No module named PySide6` | 未装依赖 | `pip install -r requirements.txt` |
| 打包版双击无反应 | 无写权限/杀软拦截 | 解压到用户目录；查看 `data/error.log`；临时关闭拦截测试 |
| `Qt platform plugin "windows" could not be found` | `_internal\platforms` 缺失 | 用 `build.ps1 -Clean` 重新构建，不要手工删 `_internal` |
| 插件页面为空/加载 0 个 | `app/plugins` 未打包或被删 | 确认 `_internal\app\plugins` 存在；重新构建 |
| 中文乱码 | 终端代码页问题；文件本身 UTF-8 | 用 PowerShell 7/Windows Terminal；不要用 GBK 保存源码 |
| 启动后无模拟事件 | 服务未启动/间隔过大 | 工作台“启动全部插件”；设置里把事件间隔调小 |
| 打包体积大 | PySide6 运行库 | 正常；可删 `_internal\PySide6\translations` 等非必要资源，但需测试 |

## 7. 重新构建清单

```text
[ ] Python 3.11+ 可用
[ ] pip install -r requirements.txt
[ ] python -m unittest discover -s tests -v  → 10 passed
[ ] python run.py  → 窗口正常
[ ] build.ps1 -Clean  → dist\WeToolPro-Replica\WeToolPro-Replica.exe
[ ] 双击 exe → 窗口正常、data 目录生成
[ ] package.ps1 -SkipBuild → release\WeToolPro-Replica-win64.zip
```

## 8. 开发入口

- 加插件：复制 `app/plugins/WPAcceptNewFriend` → 改 `manifest.json` 的 `id/name/group/ui/version/actions/settings_schema` → 改 `plugin.py` 的 `default_config` 与 `on_event`/`execute_task`；
- 加页面类型：`app/ui/pages/factory.py` 注册新 `ui_type`；
- 接真实微信：扩展 `bridge/WeToolBridge.cs` 的命令和 `app/core/service.py` 的 `NativeWeChatService`；
- 改主题：`app/ui/theme.py`；
- 改数据表：`app/core/database.py` 的 `SCHEMA` 与迁移函数。

## 9. 已验证记录

| 项目 | 结果 | 证据 |
|---|---|---|
| 源码启动 | 通过 | 27 插件、0 错误、27 页面可打开 |
| 单元测试 | 15/15 通过（默认跳过 2 项真实桥测试） | `python -m unittest discover -s tests -v` |
| PyInstaller 构建 | 通过 | `dist\WeToolPro-Replica\WeToolPro-Replica.exe` |
| 打包版启动 | 通过 | 进程运行、窗口标题正常、截图 `_analysis/packaged_main.png` |
| 打包版数据 | 通过 | exe 同级 `data/wetool.db`、`data/settings.json` 生成 |
| 打包版插件资源 | 通过 | `_internal\app\plugins` 30 项、`_internal\assets\logo.png` 存在 |

> `dist/` 与 `release/` 为构建产物，默认不提交版本库；需要交付时直接带走 `dist\WeToolPro-Replica` 或 `release\WeToolPro-Replica-win64.zip`。
