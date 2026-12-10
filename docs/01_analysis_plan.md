# 目标任务分析方案

> 项目：WeToolPro（黑猫企业版）逆向分析与复刻
> 样本目录：`目标任务/防封企业版`
> 复刻目录：`复刻任务/WeToolReplica`
> 分析工具：REA（Ghidra 12.1.4 provider）+ PE 结构解析 + 资源/字符串取证 + 配置文件解析
> 版本：2026-12-07

---

## 1. 任务理解

用户要求分两步交付：

1. **分析**：用 REA 分析目标任务中的目标应用，完整梳理所有可识别功能、交互流程、依赖关系；无法确认的功能单独列出并说明原因，不得臆造。
2. **复刻**：依据分析结果实现一套可运行、可构建、便于打包成新软件并继续开发的复刻版本。

最终交付四件套：

| 编号 | 交付物 | 对应文件 |
|---|---|---|
| 1 | 目标应用功能清单与复刻对照表 | `docs/02_feature_matrix.md` |
| 2 | 完整项目源码和必要配置 | `WeToolReplica/` 全目录 |
| 3 | 运行、构建和打包步骤 | `docs/04_build_run_package.md` + `README.md` |
| 4 | 与"全部复刻"要求的差异、待确认项及后续开发入口 | `docs/05_gaps_and_questions.md` |

---

## 2. 样本身份与证据基线

### 2.1 目标应用

| 项 | 值 |
|---|---|
| 产品名 | WeToolPro（黑猫企业版，界面/协议文本称 WeTool） |
| 主程序 | `WeToolPro.exe`，3,523,104 字节，PE32 x86，image base `0x400000` |
| SHA-256 | `76346985a99757d2bdc6e126111e328158471b4f0568ae476e5014475d82aae4` |
| 技术栈 | Qt5 Widgets + QPluginLoader 插件体系 + 自研 WeCore 微信操作层 |
| 配套客户端 | 微信 2.8.0.121（`WeChat/WeChat.exe`，`WeChatWin.dll` 25,651,280 字节） |
| 插件 | `WePlugins/` 下 27 个插件 DLL（每个含 DLL + JSON + 双套图标） |
| 插件市场 | `plugin_config_dev.json`（27 条插件元数据、5 个分组） |
| 授权/卡层 | `_card_layer_backup/hmrjxc41.exe` + `.lic`；根目录 12 个 888,832 字节 `.dat` 文件（用途未确认） |

### 2.2 证据来源

| 证据 | 方法 | 用途 |
|---|---|---|
| PE 头/段/导入导出 | REA `binary_overview`、`inspect_native_exports` | 架构、依赖、导出 API |
| 函数清单 | REA `list_procedures`（17,097 个）、`analyze_function` | 定位加载器、插件管理、主窗口逻辑 |
| 字符串 | REA `search_strings`（4,196 条 Ghidra 定义字符串）+ PE 节区 UTF-8/UTF-16/GBK 扫描 | UI 文案、配置键、URL、类名、信号槽 |
| 插件元数据 | `plugin_config_dev.json`、`WePlugins/groups.json`、各插件 JSON | 插件清单、版本、分组、描述 |
| 插件 UI 词表 | 27 个插件 DLL 的 `.rdata` UTF-16 字符串 | 每个插件的真实设置项与操作项 |
| 依赖目录 | `WeChatVersion/` 12 个版本兼容层、Qt5 DLL 清单 | 版本适配与运行依赖 |

### 2.3 证据限制（必须随结论一起阅读）

- Ghidra 未能加载 PDB（`WeToolPro.pdb` load state unknown），主程序函数名为 `FUN_xxxx`，函数边界与语义依赖反编译推断。
- 未在真实微信账号上运行目标程序，未做注入/协议抓包；所有微信侧行为来自导出 API 名称、字符串与插件 UI 语义，属于**静态可识别**范围。
- 12 个 `.dat` 文件、授权卡层 `hmrjxc41.exe`、服务器接口 `s.weituibao.com` 的具体报文格式未解析，标注为未知。
- 插件 DLL 的部分界面由动态代码生成，字符串覆盖不完整；已在功能表中标注"部分可识别"。

---

## 3. 分析方案（阶段化）

### 阶段 0：样本清点与身份固化

- 枚举目录、文件哈希、PE 架构、版本资源；
- 确认主程序、核心 DLL、插件目录、微信版本目录、配置文件；
- 产出：样本清单与本报告第 2 节。

### 阶段 1：主程序架构与启动链

- REA 装载 `WeToolPro.exe`，读取段表、导入表、字符串；
- 定位 Qt 插件加载路径 `/WePlugins/`（字符串 xref `0x4e2f40`）；
- 梳理启动顺序：环境检查 → 启动/连接微信 → 版本适配（WeChatVersion）→ 登录 → 插件扫描 → 主窗口；
- 产出：启动时序图、依赖图。

### 阶段 2：插件框架与接口契约

- 从插件 DLL 导出表确认统一接口：`IMainPageInterfacePro`
  - `mainPage() -> QWidget*`
  - `StartWork()` / `StopWork()`
  - `Release()` / `SetStyleSheet(QString)`
  - Qt 元数据 `WeTool.QWePlugins.IMainPageInterface(Pro)`
- 从主程序字符串确认插件管理对象：`CPluginCenter`、`CPluginContainer`、`CPluginData`、`CPluginGroup`、`CPluginItem`、`CPluginOperation`、`CWePluginMgrPage`、`CWePluginWrap`；
- 确认状态持久化键：`WPPagePluginMgr.installed_plugin_list` / `enabled_plugin_list` / `tab_plugin_list`；
- 确认插件市场下载 URL 模板与 zip 解包组件（`Zip/7z.exe`）；
- 产出：插件生命周期图、插件 SDK 规格。

### 阶段 3：WeCore 微信操作层

- `WeCore.dll` 84 个导出，按域归类：
  - 会话/登录：`IsWeChatLogin`、`LaunchWeChat`、`WeChatLoginWnd`、`WeChatPid`、`Logout`、`QueryQRCode`
  - 消息：`SendMsg`、`ForwardMsg`、`RevokeMsg`、`GetChatRoomMsg`、`GetFavItemMsg`
  - 好友：`AcceptFriend`、`AddFriend`、`DeleteFriend`、`ModifyAddFriendMsg`、`SetRemark`、`RequestUserDetail`
  - 群：`AddNewRoom`、`InviteToRoom`、`DelRoomMember`、`SetRoomName`、`SetRoomAnnouncement`、`GetRoomInfo`
  - 任务调度：`IWork` 队列（`Append/Do/Next/SetDelayTime/SetSendMsgInterval`）
- 产出：WeCore API 映射表；复刻版以 `WeChatService` 抽象接口 + `MockWeChatService` + `WeCoreAdapter`（ctypes 绑定骨架）实现。

### 阶段 4：逐插件功能梳理

对 27 个插件逐一执行：

1. 读取 `WePlugins/<id>/<id>.json` 元数据；
2. 扫描 DLL `.rdata` 的 UTF-16 中文字符串，提取设置项/按钮/提示；
3. 结合描述、标签、关键词，整理：
   - 触发条件（事件、关键词、时间、成员状态）
   - 执行动作（通过/发送/邀请/踢出/打标签/统计/导出）
   - 目标对象（好友/群/群成员/标签）
   - 配置项与默认值
   - 依赖（WeCore API、服务器、其他插件）
4. 标注可识别度：`confirmed` / `partial` / `unknown`。

### 阶段 5：交互流程与依赖图

- 主流程：启动 → 登录 → 插件加载 → 页面交互 → 任务入队 → 微信执行 → 回调/日志；
- 插件流程：配置 → 启动 → 事件订阅 → 条件匹配 → 动作 → 记录；
- 依赖分类：Qt5 运行库、微信客户端与版本层、WeCore/QWeBasic、插件市场服务、第三方机器人平台、本地数据库/日志。

### 阶段 6：复刻架构设计

- **技术栈**：Python 3.11+ / PySide6 6.12（Qt Widgets），SQLite 持久化，JSON 插件清单；
- **分层**：UI 层 / 插件 SDK 层 / 自动化引擎 / 数据层 / 微信适配层；
- **插件机制**：内置插件 = `app/plugins/<id>/plugin.py` + `manifest.json`；外部插件 = `plugins/<id>/` 动态导入；
- **可运行性**：内置 `MockWeChatService` 提供演示数据与事件流，无需真实微信即可运行全部界面与自动化逻辑；
- **可扩展性**：`WeChatService` 抽象可替换为真实 `WeCoreAdapter`；任务调度器、规则引擎、页面组件均可复用；
- **打包**：PyInstaller `--onedir`/`--onefile`，提供 `build.ps1` 与 `.spec`。

### 阶段 7：验收

- 单元测试：规则引擎、数据库、插件管理器；
- 启动测试：`python run.py` 打开主窗口、插件中心 27 项、至少 12 个插件页面可交互；
- 构建测试：`pip install -r requirements.txt` + `python -m pytest` + `pyinstaller WeToolReplica.spec`；
- 文档核对：功能表每一行有原应用证据、复刻实现位置、差异说明。

---

## 4. 功能梳理维度（功能表字段）

| 字段 | 说明 |
|---|---|
| 模块 | 主程序 / 插件 / 核心服务 |
| 原功能 | 原应用可识别的功能点 |
| 原证据 | 字符串、导出、配置文件、类名等 |
| 触发/输入 | 事件、条件、用户操作 |
| 处理 | 执行逻辑 |
| 输出/结果 | 消息、成员变更、统计数据、日志 |
| 复刻状态 | 完整 / 部分 / 占位 / 不适用 |
| 复刻位置 | 源码文件/类 |
| 差异说明 | 与原文不一致或未实现的原因 |

---

## 5. 复刻范围与"全部复刻"定义

"全部复刻"在本项目中定义为：

1. **界面壳层**：主窗口、导航、插件页容器、插件中心、设置、状态栏；
2. **插件框架**：27 个插件的注册、启停、标签页、配置持久化；
3. **功能逻辑**：27 个插件在 `MockWeChatService` 上可执行的核心规则/任务/统计；
4. **数据层**：联系人、群、成员、消息、任务、日志、积分、统计的持久化；
5. **可扩展点**：真实微信适配器接口、第三方机器人 API 适配器、插件市场离线包安装。

不包含（见差异表）：

- 真实微信 2.8.0.121 注入与协议调用（需要 WeCore.dll + 微信客户端 + 授权环境，且原实现闭源）；
- `s.weituibao.com` 线上插件市场与授权校验；
- `.dat` 加密资源与卡层程序的内部格式；
- 原版像素级 UI 复刻（复刻版为同信息架构的现代化重绘）。

---

## 6. 执行顺序

1. 固化样本清单与哈希；
2. REA 主程序/核心 DLL 分析；
3. 插件元数据 + UI 词表整理；
4. 输出功能表初稿；
5. 搭建复刻项目骨架（core/ui/plugins）；
6. 实现插件 SDK 与 27 个插件；
7. 联调 Mock 服务、跑单元测试；
8. 打包验证；
9. 输出差异表、待确认项与后续开发入口；
10. 交付源码、文档、构建脚本。
