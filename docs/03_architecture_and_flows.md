# 架构与交互流程

> 目标应用：WeToolPro（黑猫企业版）`目标任务/防封企业版/WeToolPro.exe`
> 复刻实现：`复刻任务/WeToolReplica`
> 证据基线：`docs/01_analysis_plan.md` 第 2 节；静态分析产物在 `复刻任务/_analysis/`

## 1. 目标应用总体架构

目标程序是 **Qt5 Widgets 主程序 + QPluginLoader 插件容器 + WeCore 微信操作层 + 版本适配层 + 卡层/插件市场** 的组合。主程序负责壳、导航、插件生命周期和配置；27 个业务插件各自是独立 DLL，通过统一接口挂载页面与后台工作线程；真正操作微信的调用集中在 `WeCore.dll`（84 个导出）与 `QWeBasic.dll`。

```mermaid
flowchart TB
    A[WeToolPro.exe<br/>Qt5 主程序] --> B[QPluginLoader / WePlugins]
    A --> C[CPluginCenter / CPluginContainer]
    A --> D[配置与状态<br/>plugin_config_dev.json / QSettings]
    A --> E[WeCore.dll<br/>84 exports]
    A --> F[QWeBasic.dll / QtUtils.dll]
    B --> G[27 个业务插件 DLL]
    G --> H[IMainPageInterfacePro<br/>mainPage/StartWork/StopWork/Release]
    G --> E
    E --> I[微信 2.8.0.121<br/>WeChatWin.dll]
    A --> J[WeChatVersion<br/>12 个版本兼容层]
    A --> K[卡层 hmrjxc41.exe + .lic]
    A --> L[插件市场 s.weituibao.com]
    A --> M[本地配置/日志/数据库文件]
```

### 1.1 主程序壳层

从主程序字符串与 PE 结构可识别的对象/职责：

| 对象/字符串 | 推断职责 | 证据 |
|---|---|---|
| `CPluginCenter`、`CPluginContainer` | 插件中心与容器 | `WeToolPro.exe` 字符串 |
| `CPluginData`、`CPluginGroup`、`CPluginItem` | 插件元数据、分组、列表项 | 同上 |
| `CPluginOperation`、`CWePluginMgrPage` | 安装/卸载/启停操作与插件管理页 | 同上 |
| `CWePluginWrap` | 插件页面包装器 | 同上 |
| `WPPagePluginMgr.installed_plugin_list` | 已安装插件列表状态键 | 同上 |
| `WPPagePluginMgr.enabled_plugin_list` | 已启用插件列表状态键 | 同上 |
| `WPPagePluginMgr.tab_plugin_list` | 已打开标签页状态键 | 同上 |
| `/WePlugins/` | 插件扫描路径 | 字符串 xref `0x4e2f40` |
| `Zip/7z.exe` | 插件包解压 | 主程序目录与字符串 |

### 1.2 插件接口契约

从插件 DLL 导出表与 Qt 元数据可识别：

```text
IMainPageInterfacePro
  mainPage() -> QWidget*
  StartWork()
  StopWork()
  Release()
  SetStyleSheet(QString)
Qt meta: WeTool.QWePlugins.IMainPageInterface(Pro)
```

生命周期：主程序扫描 `WePlugins/*/*.dll` → 读取同名 `.json` 元数据 → `QPluginLoader` 加载 → 校验接口 → `mainPage()` 取页面 → 用户点“启动”时 `StartWork()` → 停止时 `StopWork()` → 退出/卸载时 `Release()`。插件内部用 Qt 信号槽与工作线程执行后台任务，状态写回主程序配置。

### 1.3 微信操作层

`WeCore.dll` 的 84 个导出按域归类（完整清单见 `docs/06_dependency_and_evidence.md`）：

| 域 | 代表导出 | 用途 |
|---|---|---|
| 会话/登录 | `IsWeChatLogin`、`LaunchWeChat`、`WeChatLoginWnd`、`WeChatPid`、`Logout`、`QueryQRCode` | 启动、登录状态、二维码 |
| 消息 | `SendMsg`、`ForwardMsg`、`RevokeMsg`、`GetChatRoomMsg`、`GetFavItemMsg` | 文本/群发/转发/撤回/拉取 |
| 好友 | `AcceptFriend`、`AddFriend`、`DeleteFriend`、`ModifyAddFriendMsg`、`SetRemark`、`RequestUserDetail` | 好友请求与资料 |
| 群 | `AddNewRoom`、`InviteToRoom`、`DelRoomMember`、`SetRoomName`、`SetRoomAnnouncement`、`GetRoomInfo` | 建群、邀请、踢人、群资料 |
| 调度 | `IWork::Append/Do/Next/SetDelayTime/SetSendMsgInterval` | 任务队列与发送间隔 |

### 1.4 版本适配与依赖

`WeChatVersion/` 下有 12 个版本目录，说明主程序按微信客户端版本加载不同的适配层；目标配套客户端为 2.8.0.121。Qt5 运行库、`QtWebEngine`、`QZXing2`、`log4cxx` 等随包分发。复刻版不依赖这些 DLL，只保留同构的接口与配置语义。

## 2. 目标应用交互流程

### 2.1 启动链

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as WeToolPro.exe
    participant W as 微信客户端
    participant P as 插件容器
    U->>M: 双击启动
    M->>M: 环境检查/加载 Qt 插件
    M->>W: LaunchWeChat / IsWeChatLogin
    W-->>M: 登录窗口/登录状态
    M->>M: 按 WeChatVersion 选择适配层
    M->>P: 扫描 WePlugins，读取 JSON 元数据
    P-->>M: 插件列表/分组
    M->>U: 主窗口 + 插件中心/工作台
    U->>P: 打开插件页、启动插件
    P->>W: 通过 WeCore 执行消息/好友/群操作
    W-->>P: 回调/结果
    P-->>U: 页面状态、日志、统计
```

### 2.2 插件通用流程

```mermaid
flowchart LR
    A[读取插件 JSON/配置] --> B[加载页面 mainPage]
    B --> C[用户配置规则/任务]
    C --> D[StartWork 启动]
    D --> E[订阅消息/好友/群/邀请事件]
    E --> F{规则命中?}
    F -- 否 --> E
    F -- 是 --> G[调用 WeCore 执行动作]
    G --> H[写日志/更新统计/UI]
    H --> E
    D --> I[StopWork 停止]
```

### 2.3 任务型插件的调度

群发、加好友、邀请、SOP、拼多多发单等插件采用“任务队列 + 间隔控制”的模式：页面把目标、内容、时间、频率写入任务；后台线程按 `SetSendMsgInterval`/`SetDelayTime` 控制节奏；任务状态包括待执行、执行中、已完成、已过期。复刻版用 `TaskScheduler` 与 SQLite `tasks` 表实现同样的状态机。

## 3. 复刻版架构

```mermaid
flowchart TB
    A[run.py] --> B[app.main]
    B --> C[QApplication + QSS]
    B --> D[PluginContext]
    D --> E[Database SQLite]
    D --> F[Settings JSON]
    D --> G[MockWeChatService / WeCoreAdapter]
    D --> H[TaskScheduler]
    B --> I[PluginManager]
    I --> J[27 个内置插件<br/>app/plugins/*/plugin.py]
    I --> K[外部插件<br/>plugins/*/plugin.py]
    B --> L[MainWindow]
    L --> M[Sidebar + Tabs]
    L --> N[HomePage / PluginCenter / SettingsPage]
    L --> O[27 个插件页面<br/>app/ui/pages/*]
    J --> P[PluginBase 规则引擎]
    J --> Q[Mock 数据/事件]
    Q --> E
```

### 3.1 分层

| 层 | 文件 | 职责 |
|---|---|---|
| 入口 | `run.py`、`app/main.py` | QApplication、上下文装配、主窗口 |
| 核心 | `app/core/*` | 数据库、模型、设置、调度、规则、服务适配、插件基类/管理器 |
| UI 壳 | `app/ui/main_window.py`、`home_page.py`、`plugin_center.py`、`settings_page.py`、`theme.py`、`widgets.py` | 导航、工作台、插件中心、设置、通用组件 |
| 页面 | `app/ui/pages/*` | 规则页、任务页、列表页、统计页、通讯录、客服、机器人、素材、SOP 等页面模板 |
| 插件 | `app/plugins/<id>/plugin.py` + `manifest.json` | 27 个业务插件的配置、规则与执行逻辑 |
| 数据 | `data/wetool.db`、`data/settings.json` | SQLite 与 JSON 持久化 |

### 3.2 启动链（复刻版）

```mermaid
sequenceDiagram
    participant R as run.py
    participant M as app.main
    participant D as Database
    participant S as MockWeChatService
    participant P as PluginManager
    participant W as MainWindow
    R->>M: main()
    M->>D: 打开/初始化 data/wetool.db
    D-->>M: seed_if_empty()
    M->>S: 创建 Mock 服务
    M->>P: load_all() 扫描 app/plugins
    P-->>M: 27 个插件 + 错误列表
    M->>W: 构建主窗口
    W->>P: ordered() 生成侧栏与标签页
    M->>S: start() 启动模拟事件流
    M->>W: show()
```

### 3.3 事件与任务流

- `MockWeChatService.event_received` 每约 3.2 秒产生一条模拟事件（群消息、好友请求、入群、群邀请、群名变更等）；
- `PluginManager.dispatch(event)` 只把事件发给“已启用且运行中”的插件；
- 插件 `on_event` 用 `RuleEngine` 匹配关键词/范围/消息类型，命中后调用 `PluginContext.service` 执行动作并写日志；
- `TaskScheduler.task_due` 每秒轮询 `tasks` 表，把到期任务交给 `plugin.on_task_due(task)`；
- 页面通过 `plugin.state_changed`、`plugin.logged` 刷新状态与日志。

### 3.4 数据模型

| 表 | 关键列 | 用途 |
|---|---|---|
| `contacts` | id, wxid, nickname, remark, tags, source, is_zombie | 好友/通讯录 |
| `groups` | id, name, owner_id, member_count, announcement, protected_name | 群 |
| `members` | group_id, contact_id, role, join_time, points | 群成员与积分 |
| `messages` | conversation_type/id, sender_id, msg_type, content, direction | 会话消息 |
| `tasks` | plugin_id, task_type, payload, status, next_run | 任务队列 |
| `logs` | plugin_id, action, target, detail, result | 运行日志 |
| `kv` | key, value | 轻量状态 |

### 3.5 服务适配层

`WeChatService` 定义统一接口：`start/stop/status`、`send_text`（支持消息类型）、`accept_friend`、`add_friend_request`、`reject_friend`、`delete_friend`、`set_remark`、`invite_members`、`remove_member`、`set_group_name`、`set_group_announcement`、`accept_group_invite`、`create_group`。三个实现：

- `MockWeChatService`：完整可运行，带种子数据与事件流，用于演示、开发和测试；
- `NativeWeChatService`：Python 64 位主程序与 32 位目标 `QWeBasic` 之间的桥服务。`bridge/WeToolBridge.exe` 是 C# x86 助手，加载目标目录的 `QWeBasic.dll` 与 Qt5 DLL，创建 `QApplication` 和 `QWeBasic::Instance`；Python 通过回环 TCP 单行 JSON 发命令。已接：`status/start/stop`、`send_text`、`set_room_announcement`、`accept_friend`、`add_friend`、`delete_friend`、`set_remark`、`set_room_name`、`remove_member`；
- `WeCoreAdapter`：ctypes 骨架，按 `WeCore.dll` 导出命名绑定；未随包分发 DLL，连接失败时 fail-closed。

模式选择在 `settings.json` 的 `wechat.service_mode`：`native`（默认，真实微信 QWeBasic 桥）、`mock`（离线模拟）、`wecore`（实验）。真实微信登录必须由用户在目标 `WeChat.exe` 窗口扫码完成；未登录时所有操作返回明确错误，UI 与插件不需要改动。

## 4. 插件页面模板与交互

| ui_type | 页面类 | 适用插件 | 交互 |
|---|---|---|---|
| `rule` | `RulePage` | 接受新好友、新好友应答、接受群邀请、关键词拉群、群名守护、自动踢人、群成员去重、欢迎新人、踢私加好友、监控加好友 | 规则表 + 关键词/模板/范围 + 启停 + 日志 |
| `task` | `TaskPage` | 加群好友、群发、僵尸粉、多群转发、批量群邀请、拼多多发单、社群裂变、SOP | 目标选择 + 内容/参数 + 定时 + 任务表 + 日志 |
| `list` | `ListPage` | 黑名单、白名单 | 搜索、添加、导入、清空、名单表 |
| `contacts` | `ContactsPage` | 通讯录 | 搜索/标签筛选、增删改、群导入、批量备注/标签/免打扰/退群、CSV 导出、自动标签规则 |
| `chat` | `ChatPage` | 客服 | 会话列表、消息流、多类型发送、快捷回复、提醒关键词、加好友/移群/群公告/名片 |
| `bot` | `BotPage` | 机器人 | 平台/密钥、默认回复、生效时段、回复对象、关键词库 |
| `material` | `MaterialPage` | 素材库 | 分类、搜索、新增/删除、发送 |
| `stats` | `StatsPage` | 操作日志、积分统计、数据统计 | 筛选、汇总卡片、明细表、导出 |

## 5. 依赖关系

### 5.1 目标依赖

- Qt5：`Qt5Core/Gui/Widgets/Network/Sql/WebEngine/WebSockets/...`；
- 微信：`WeChat/WeChat.exe`、`WeChatWin.dll` 2.8.0.121；
- 核心：`WeCore.dll`、`QWeBasic.dll`、`QtUtils.dll`、`QZXing2.dll`；
- 版本层：`WeChatVersion/` 12 个目录；
- 插件：`WePlugins/` 27 个 DLL + JSON + 图标；
- 服务：`s.weituibao.com` 插件市场/授权；`_card_layer_backup/hmrjxc41.exe` 卡层；
- 运行库：VC++ 2015-2022、log4cxx、OpenSSL 1.0.x（`libeay32/ssleay32`）。

### 5.2 复刻依赖

- Python 3.11+（当前验证 3.14.7）；
- PySide6 6.12.1；
- 标准库：sqlite3、json、csv、ctypes、threading、uuid、dataclasses；
- 打包：PyInstaller 6.22.3；
- 无网络、无微信客户端、无 DLL 依赖即可运行。

## 6. 扩展点

1. **真实微信适配器**：实现 `WeChatService`，替换 Mock；
2. **新插件**：复制 `app/plugins/_template`（或任一插件目录），改 `manifest.json` 的 `id/name/group/ui/actions/settings_schema`，实现 `plugin.py` 的 `default_config`、`on_event`、`on_task_due`；
3. **外部插件**：放到 `plugins/<id>/`，`PluginManager` 自动扫描；
4. **插件包安装**：`PluginManager.install_package(zip)` 解压到 `plugins/`（已有实现）；
5. **页面模板**：新增 `ui_type` 时在 `app/ui/pages/factory.py` 注册；
6. **服务端/机器人**：在 `BotPage` 的 platform 适配层接入真实 API；
7. **打包**：`build.ps1` / `package.ps1`。

## 7. 交互流程的可验证范围

已在本机验证：应用启动、27 个插件加载、27 个页面打开、Mock 事件流、规则匹配、任务调度、通讯录批量操作、消息多类型发送、CSV 导出、单元测试；真实微信已登录环境下读取并同步 486 个群/1189 位联系人，打包版启动后自动落库。未在真实微信上验证：注入、协议、群成员批量拉取、卡层授权、插件市场下载。差异与待确认项见 `docs/05_gaps_and_questions.md`。
