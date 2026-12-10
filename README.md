# WeTool Pro 复刻版

基于对 `目标任务/防封企业版/WeToolPro.exe` 的静态分析，使用 **Python 3 + PySide6 + SQLite** 重建的可运行、可构建、可打包的同构版本。界面、插件分组、页面类型、配置项、规则/任务/日志/统计链路按目标可识别信息复刻；27 个业务插件全部有可运行实现。默认使用 **32 位 QWeBasic 桥接真实微信**：自动定位目标 `WeChat.exe`，连接后执行已接入的文本消息、群公告和部分好友/群操作；设置页可切回内置 Mock 服务离线演示。

![运行截图](docs/images/main.png)

![插件中心](docs/images/plugin_center.png)

![真实微信设置](docs/images/native_settings.png)

## 快速开始

```powershell
cd "D:\大肥鱼的任务栏\完整复刻2\复刻任务\WeToolReplica"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

首次启动自动创建 `data/wetool.db` 与 `data/settings.json`，内置 48 好友、10 个群、示例消息与任务。

## 真实微信连接（可选）

目标应用是 32 位 Qt5；复刻主程序是 64 位 Python。真实微信连接通过 `bridge/WeToolBridge.exe`（C# x86，.NET Framework 4.0）完成，桥接加载目标目录中的 `QWeBasic.dll`/Qt5 DLL 并调用 QWeBasic 导出。

```powershell
# 1. 编译 32 位桥（Windows 自带 .NET Framework 4.0 即可）
powershell -ExecutionPolicy Bypass -File .\bridge\build_bridge.ps1

# 2. 启动复刻版，进入“系统设置”
python run.py
```

在“系统设置 → 微信与数据源”中：

1. “目标应用目录”指向 `目标任务\防封企业版`（默认自动探测）；
2. “32 位桥接程序”指向 `bridge\WeToolBridge.exe`；
3. 服务模式选择“真实微信（32 位 QWeBasic 桥）”，保存并重启应用；
4. 目标 `WeChat.exe` 会启动；在微信窗口完成扫码登录；
5. 用“真实微信连接测试”查询状态、发送测试文本（目标填 `filehelper` 或真实 wxid）。

如果设置页显示“目标应用目录不存在”，确认目标目录是 `...\完整复刻2\目标任务\防封企业版`，不是 `...\复刻任务\WeToolReplica\目标任务`；打包版的桥接程序应指向 `_internal\bridge\WeToolBridge.exe`，源码版指向 `bridge\WeToolBridge.exe`。最新版会自动探测正确目录，旧配置中的失效路径会自动回退到默认值。

已接入桥命令：`status`、`start`、`stop`、`open_wechat`、`show_wechat`、`send_text`、`send_msg`、`set_room_announcement`、`accept_friend`、`add_friend`、`delete_friend`、`set_remark`、`set_room_name`、`remove_member`、`get_rooms`、`get_contacts`、`get_members`、`invite_members`、`accept_group_invite`、`poll_events`。群列表/通讯录通过直接扫描微信进程联系人树与群节点获取；消息发送支持文本、图片、文件、视频、链接、名片、小程序；群成员缓存为空时返回明确提示，不伪造成功。

## 构建与打包

```powershell
# 构建 onedir exe
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Clean

# 生成 release\WeToolPro-Replica-win64.zip
powershell -ExecutionPolicy Bypass -File .\package.ps1 -SkipBuild
```

产物：`dist\WeToolPro-Replica\WeToolPro-Replica.exe`（约 118 MB）。

## GitHub 发布与一键更新

GitHub Releases + 自更新脚本是这套分发方式里最省事的组合：以后不需要每次手动解压覆盖，客户端双击 `更新.cmd` 就会检查最新 Release、下载并替换程序，同时保留本地 `data` 数据库。

1. 在 GitHub 建一个仓库，例如 `WeToolReplica`。
2. 打开 `updater.ps1`，把顶部两行改成你的账号和仓库名：

```powershell
$Owner = "你的GitHub用户名"
$Repo  = "WeToolReplica"
```

3. 把项目推送到 GitHub：

```powershell
git init
git add .
git commit -m "WeToolPro Replica 3.5.0"
git branch -M main
git remote add origin https://github.com/你的用户名/WeToolReplica.git
git push -u origin main
```

4. 发布新版本只需打 tag 并推送：

```powershell
git tag v3.5.1
git push origin v3.5.1
```

`.github/workflows/release.yml` 会在 GitHub Actions 的 Windows runner 上编译桥接、打包 PyInstaller、上传 `WeToolPro-Replica-win64.zip` 和 `WeToolPro-Replica-src.zip` 到 Release。

5. 客户端的更新方式：把 `更新.cmd`、`updater.ps1`、`VERSION` 一起放在运行包根目录；双击 `更新.cmd`。脚本会：

- 读取 `VERSION`；
- 请求 GitHub Release API；
- 下载 `WeToolPro-Replica-win64.zip`；
- 解压并覆盖程序文件；
- 不覆盖 `data` 目录；
- 更新 `VERSION` 后启动新程序。

首次打包前先改好 `updater.ps1` 的账号，`package.ps1` 会自动把 `updater.ps1`、`更新.cmd`、`VERSION` 放进运行包。

## 功能范围

- 主程序：工作台、插件中心、设置、通讯录、客服、任务、统计、日志、标签页、搜索；
- 27 个插件：接受新好友、黑名单、素材库、通讯录、多群转发、操作日志、加群好友、机器人、客服、群发、僵尸粉、拼多多发单、社群裂变、新好友应答、接受群邀请、踢私加好友、监控加好友、批量群邀请、关键词拉群、积分统计、群名守护、自动踢人、群成员去重、数据统计、欢迎新人、SOP、白名单；
- 能力：规则引擎（精确/包含/前缀/正则/范围）、任务调度（即时/单次/每天/每周/每月/间隔）、多类型消息、批量通讯录、CSV 导入导出、日志与统计、插件 zip 安装；
- 默认真实微信模式：通过 `NativeWeChatService` + 32 位 QWeBasic 桥接入（详见上一节）；无需微信客户端时可切到内置 Mock 服务完整演示；`WeCoreAdapter` 保留为 ctypes 研究骨架。

完整对照见 [功能矩阵](docs/02_feature_matrix.md)，架构见 [架构与流程](docs/03_architecture_and_flows.md)。

## 目录结构

```text
WeToolReplica/
  run.py                     # 源码入口
  requirements.txt
  WeToolReplica.spec         # PyInstaller 配置
  build.ps1 / package.ps1
  bridge/                    # 32 位 QWeBasic 桥（C# 源码 + build_bridge.ps1）
  app/
    main.py                  # QApplication + 上下文装配
    core/                    # 数据库/模型/设置/调度/规则/服务/插件基类
    ui/                      # 主壳、页面模板、组件、主题
    plugins/                 # 27 个插件（manifest.json + plugin.py）
  assets/                    # logo、app.ico
  data/                      # 运行时生成（db/settings）
  docs/                      # 分析方案、功能矩阵、架构、构建、差异、证据
  tests/                     # 22 项单元测试（默认跳过 2 项真实桥测试）
```

## 文档

| 文档 | 内容 |
|---|---|
| [01_analysis_plan.md](docs/01_analysis_plan.md) | 分析方案、证据来源、复刻策略、风险 |
| [02_feature_matrix.md](docs/02_feature_matrix.md) | 目标功能清单与 27 插件对照表 |
| [03_architecture_and_flows.md](docs/03_architecture_and_flows.md) | 目标/复刻架构、启动链、交互流程、数据模型 |
| [04_build_run_package.md](docs/04_build_run_package.md) | 运行、构建、打包、配置、FAQ |
| [05_gaps_and_questions.md](docs/05_gaps_and_questions.md) | 差异、未识别项、待确认项、后续开发入口 |
| [06_dependency_and_evidence.md](docs/06_dependency_and_evidence.md) | 依赖清单、哈希、导出、插件元数据、证据索引 |

## 测试

```powershell
python -m unittest discover -s tests -v
```

预期 22 项测试中 20 项通过、2 项真实桥集成测试默认跳过；设置 `WETOOL_RUN_NATIVE_TESTS=1` 后，native 4 项全部通过。

## 已知边界

- 真实微信桥接已接通 QWeBasic 的启动/登录检测、文本/图片/文件/视频/链接/名片/小程序发送、群公告、好友操作、真实群列表/通讯录同步（直接扫描微信进程联系人树与群节点，实测 486 群/1189 联系人）、批量邀请、接受群邀请；群成员缓存为空时明确提示。扫码登录必须由用户在微信窗口完成；原生事件回调已安装并可通过 `poll_events` 取事件，但 `QWeRecvMsg` 正文结构尚未解析落库；
- 卡层授权、插件市场在线更新、部分第三方平台 API 未实现；
- 未识别的目标功能列在 [差异与待确认项](docs/05_gaps_and_questions.md)，没有臆造；
- 默认真实微信服务，适合直接连接目标客户端；离线演示可在设置页切到 Mock；真实微信入口在 `app/core/service.py` 的 `NativeWeChatService`。

## 二次开发

- 新插件：复制任一 `app/plugins/<id>/`，改 `manifest.json` 与 `plugin.py`；
- 新页面：在 `app/ui/pages/factory.py` 注册 `ui_type`；
- 真实微信：扩展 `bridge/WeToolBridge.cs` 的命令与 `NativeWeChatService` 的方法；
- 授权：按 `docs/05_gaps_and_questions.md` 第 6.5 节自建 license 服务。
