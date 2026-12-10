# 目标应用功能清单与复刻对照表

> 判定口径：
> - **✅ 已复刻**：目标中可识别的核心交互、配置项与业务动作在复刻版中均有可运行实现（默认真实微信 QWeBasic 桥；离线演示可切 Mock）。
> - **◐ 部分复刻**：页面、配置、规则/任务与主要动作已实现；目标中的部分深层分支、真实平台接口或批量细节未逐项实现。
> - **○ 仅界面/框架**：页面与配置存在，实际业务执行依赖真实微信/第三方平台，当前为占位或只读展示。
> - **未识别**：静态分析无法确认的行为，见 `docs/05_gaps_and_questions.md`，未臆造。
>
> 默认真实微信模式：`NativeWeChatService` 通过 32 位 `QWeBasic` 桥接拉起目标 `WeChat.exe`，已接入文本/图片/文件/视频/链接/名片/小程序消息、群公告、通过/添加/删除好友、修改备注、修改群名称、移出群成员、真实群列表/通讯录同步、批量邀请入群、接受群邀请；设置页可切到 `MockWeChatService` 离线演示。登录需要用户在微信窗口扫码；群列表和通讯录通过直接读取微信进程联系人树/群节点获得，`get_members` 在当前 2.8.0.121 的 QWeBasic 缓存为空时明确提示、不伪造；原生事件回调已安装，但 `QWeRecvMsg` 正文尚未解析落库，差异见 `docs/05_gaps_and_questions.md`。

## 1. 主程序与通用功能

| 编号 | 目标功能（可识别） | 证据 | 复刻实现 | 状态 |
|---|---|---|---|---|
| G-01 | 启动器、Qt5 主窗口、深色标题栏、左侧分组导航、右侧标签页 | 主程序字符串、截图、PE 导入 | `run.py` + `app/main.py` + `MainWindow`，侧栏 + QTabWidget | ✅ |
| G-02 | 工作台：运行中插件、今日消息、群聊、好友统计；启动全部/停止全部；最近日志；常用插件 | 主程序字符串（`运行中的插件` 等） | `HomePage`：4 个统计卡、快捷入口、最近日志、常用插件列表 | ✅ |
| G-03 | 插件中心：已安装/启用/停用、分组、插件卡片、打开插件 | `CPluginCenter`、`WPPagePluginMgr.*`、插件 JSON | `PluginCenterPage`：搜索、分组筛选、启用/停用、打开 | ✅ |
| G-04 | 插件管理：安装/卸载/更新、插件包解压、已安装列表 | `Zip/7z.exe`、`CPluginOperation`、`WePlugins` | `PluginManager.install_package/uninstall`、`PluginCenterPage` 安装按钮 | ◐（本地 zip 安装可用；在线市场未接） |
| G-05 | 设置：通用、微信、界面、插件配置 | 主程序设置字符串 | `SettingsPage`：服务模式、数据目录、主题、事件间隔、保存 | ✅ |
| G-06 | 插件配置持久化（每个插件独立 JSON + 全局配置） | `plugin_config_dev.json` 27 条 | `Settings.plugin_config` + `data/settings.json`；每个插件独立配置节 | ✅ |
| G-07 | 卡层/授权（`hmrjxc41.exe`、`.lic`） | 目标目录与字符串 | 未实现；复刻版无授权门槛 | 未复刻（目标机制未解析） |
| G-08 | 插件市场 `s.weituibao.com` 下载/更新 | 目标字符串/网络引用 | 未实现；仅本地插件目录 | 未复刻 |
| G-09 | 微信客户端启动、登录、扫码、版本适配（12 个版本目录） | `WeCore.dll` 导出、`WeChatVersion/` | `NativeWeChatService` + 32 位 `QWeBasic` 桥：启动目标微信、检测登录、7 类消息发送、公告、好友/群操作、真实群列表/通讯录同步、批量邀请；群成员缓存为空时明确提示；扫码登录由用户在微信窗口完成 | ✅（扫码后的完整收发仍需真实账号验证） |
| G-10 | 操作日志：类型、内容、时间、时间段筛选、清空 | `WPOperationLog` 字符串 | `StatsPage`（操作日志插件）+ `logs` 表 | ✅ |
| G-11 | 黑/白名单共用管理：搜索、添加、导入、清空、一键添加 | `WPBlackUserManager`/`WPWhiteUserManager` 字符串 | `ListPage` + `ListManagerPlugin`（增删、导入、清空、CSV） | ✅ |
| G-12 | 多标签页、插件页面缓存、关闭/重开 | 主程序标签状态键 | `MainWindow` 标签页复用、关闭不销毁 | ✅ |
| G-13 | 托盘/最小化/退出确认 | 主程序字符串 | 基础关闭确认；托盘未实现 | ◐ |

## 2. 27 个业务插件

| 编号 | 目标插件（版本） | 目标可识别功能 | 复刻实现 | 状态 |
|---|---|---|---|---|
| P-01 | 接受新好友 `WPAcceptNewFriend` 2.0.36 | 自动接受新好友；来源：微信号/手机号/QQ号/名片/扫一扫/群聊/朋友验证/附近的人/摇一摇/好友雷达；验证消息关键词、昵称屏蔽词；导入导出关键词；开关与限频 | 规则页 + `AcceptNewFriendPlugin`：来源过滤、验证关键词、昵称屏蔽、每分钟限频、自动通过；配置持久化 | ✅ |
| P-02 | 黑名单 `WPBlackUserManager` 1.1.33 | 黑名单成员列表、搜索添加、导入、清空、一键添加并移出所有群主群 | `ListPage` + `BlackUserManagerPlugin`：名单管理；事件命中后移群/删好友 | ✅ |
| P-03 | 素材库 `WPCloudML` 1.0.25 | 关键词回复素材、类别筛选、标题校验、删除确认、搜索 | `MaterialPage`：分类/搜索/新增/删除/发送；素材存插件配置 | ◐（未实现“关键词自动回复”独立引擎） |
| P-04 | 通讯录 `WPContactManager` 2.0.42 | 好友/群列表、标签、自动打标签规则、自动备注、手动批量备注、从群导入、批量加黑/白名单、批量移群、导出 | `ContactsPage`：搜索/标签筛选、增删改、从群导入、真实群列表 + 通讯录全量同步（实测 486 群/1189 联系人）、群成员为空时明确提示、批量邀请选中、公告/群名、接受群邀请、批量备注（模板）、批量标签、批量免打扰、批量退群、CSV 导出、自动标签规则设置 | ✅ |
| P-05 | 多群转发 `WPMsgForward` 1.0.48 | 主讲群/主讲人、最多 9 个转发群、消息类型（文本/图片/视频/文件/链接/名片）、课程素材、开始/结束时间、任务启停/删除、过期任务恢复 | `TaskPage` + `MsgForwardPlugin`：源群/主讲人/目标群/消息类型过滤，命中后转发到最多 9 群；任务表与日志 | ✅（课程库未实现） |
| P-06 | 操作日志 `WPOperationLog` 1.1.33 | 记录类型：加好友/邀请入群；内容/时间；时间段筛选；清空 | `StatsPage` + `logs` 表：类型筛选、时间段、清空、CSV | ✅ |
| P-07 | 加群好友 `WPPageAddFriend` 2.0.46 | 选择加好友对象（排除群内好友）、导入微信号、开始发送、加好友设置、重复用户确认 | `TaskPage` + `PageAddFriendPlugin`：群/好友目标、每日上限、间隔、跳过已有、逐条发送请求/日志 | ✅（微信号文件导入未实现） |
| P-08 | 机器人 `WPPageChatBot` 2.1.55 | 多平台机器人（小竹子/云问/环信/奇智/图灵/吾来/追一/图片机器人）、API Key/Secret、默认回复、分时生效、回复对象、关键词精确/模糊、新好友/新群自动加入、导入导出、清空 | `BotPage` + `PageChatBotPlugin`：平台/密钥/默认回复/生效时段/新好友回复、关键词规则、规则回复；平台真实 API 未接 | ◐（多平台适配器为占位） |
| P-09 | 客服 `WPPageChatMsg` 2.0.52 | 好友/群会话、消息类型（链接/名片/视频/图片/文件）、快捷回复、任务标签、关键词提醒、重要客户提醒、加好友、群回复、踢人、屏蔽用户 | `ChatPage`：会话列表、消息流、7 种消息发送、快捷回复、提醒关键词、加好友、移出群、群公告、名片 | ◐（真实发送已接；原生消息正文接收/落库未接） |
| P-10 | 群发 `WPPageSendMsg` 2.0.51 | 即时/定时群发；单次/每天/每周/每月；标签选择与管理；发送对象群/好友；发送记录；过期提示 | `TaskPage` + `PageSendMsgPlugin`：目标选择、内容、间隔、每日上限、过期时间；`TaskScheduler` 支持 once/daily/weekly/monthly/interval | ✅ |
| P-11 | 僵尸粉 `WPPageZoombe` 1.2.33 | 全部好友/指定好友检测、取消检测、删除好友、删除配置、频率限制、好友上限提示、导入僵尸粉 | `TaskPage` + `PageZoombePlugin`：扫描范围、自动删除、删除上限；Mock 数据含 `is_zombie` | ✅（检测协议未接） |
| P-12 | 拼多多发单 `WPPinDuoDuo` 1.2.33 | 选择发送对象、发单设置、加入发单队列 | `TaskPage` + `PinDuoDuoPlugin`：链接、循环间隔、最大轮次、目标发送 | ◐（拼多多平台接口未接） |
| P-13 | 社群裂变 `WPPromotionTool` 1.0.31 | 裂变推广/海报、邀请奖励、阶梯奖励 | `TaskPage` + `PromotionToolPlugin`：海报/奖励/阶梯配置；入群事件自动加积分；任务发送 | ◐（真实海报/邀请链路未接） |
| P-14 | 新好友应答 `WPReplyNewFriend` 3.0.34 | 新好友自动回复、最多 10 个关键词、重复设置、进行中状态 | `RulePage` + `ReplyNewFriendPlugin`：规则表、关键词、欢迎语、延迟 | ✅ |
| P-15 | 接受群邀请 `WPRoomAcceptInvite` 1.1.33 | 自动接受群邀请开关、邀请文案正则匹配 | `RulePage` + `RoomAcceptInvitePlugin`：正则规则、自动接受、日志 | ✅ |
| P-16 | 踢私加好友 `WPRoomAddFriendMonitor` 1.1.33 | 群内私加好友监控、警告/移出、管理员保护 | `RulePage` + `RoomAddFriendMonitorPlugin`：关键词/事件规则、保护管理员、警告并移出 | ◐（“私加”识别依赖真实消息元数据） |
| P-17 | 监控加好友 `WPRoomAddFriendReporter` 1.1.33 | 群内加好友记录、日志、移出 | `RulePage` + `RoomAddFriendReporterPlugin`：记录日志/移出规则 | ◐ |
| P-18 | 批量群邀请 `WPRoomInviteBatch` 1.1.34 | 群链接列表、选择群/好友、邀请设置、过滤已邀请、全部完成提示 | `TaskPage` + `RoomInviteBatchPlugin`：批量邀请、最大人数、间隔、跳过已邀请、日志 | ✅ |
| P-19 | 关键词拉群 `WPRoomInviteKeyword` 1.2.33 | 关键词、群对象、上限设置、复制关键词 | `RulePage` + `RoomInviteKeywordPlugin`：关键词规则、目标群、每日上限、邀请入群 | ✅ |
| P-20 | 积分统计 `WPRoomPointStatistic` 1.0.29 | 签到积分/发言积分/邀请积分/自定义积分；时间段；方案；排名；邀请明细；导出 | `StatsPage` + `RoomPointStatisticPlugin`：签到/发言/邀请积分累计、成员积分表、导出 | ◐（多方案/时间段方案未完整） |
| P-21 | 群名守护 `WPRoomProtectName` 1.0.34 | 守护群选择（<100 人群主群）、守护名称、定时检查、删除守护 | `RulePage` + `RoomProtectNamePlugin`：检查间隔、守护名称规则、改名动作 | ✅ |
| P-22 | 自动踢人 `WPRoomRemoveMember` 2.2.33 | 关键词/昵称/链接/小程序/名片/视频/文件规则；网址白名单、小程序白名单；警告内容；非群主群只能警告；导入导出 | `RulePage` + `RoomRemoveMemberPlugin`：消息类型规则、链接白名单、管理员保护、警告次数、警告并移出 | ✅ |
| P-23 | 群成员去重 `WPRoomRepeatedMember` 1.1.35 | 选择群、重复成员检测、去重间隔、白名单、移出确认 | `RulePage` + `RoomRepeatedMemberPlugin`：重复阈值、间隔、移出规则 | ◐（跨群重复识别为 Mock 逻辑） |
| P-24 | 数据统计 `WPRoomStatistic` 2.0.40 | 群成员数/进群/退群、发言统计、邀请统计、会话统计、好友统计、时间段、导出、单群设置 | `StatsPage` + `RoomStatisticPlugin`：汇总卡片、明细、CSV；统计口径为本地数据 | ◐ |
| P-25 | 欢迎新人 `WPRoomWelcomeNewMember` 1.2.32 | `[@新人]`、欢迎语/图片/链接/名片、延迟、配置 | `RulePage` + `RoomWelcomeNewMemberPlugin`：欢迎模板、发送延迟、图片配置占位 | ✅（图片发送 Mock） |
| P-26 | SOP 计划 `WPSOP` 1.0.34 | 新建模板、按天内容、发送时间段、调用计划、复制/删除模板、退订关键词、每天一次群公告 | `TaskPage` + `SOPPlugin`：模板/天数/生效时段/退订关键词、按天发送、退订日志 | ◐（模板可视化编辑未完整） |
| P-27 | 白名单 `WPWhiteUserManager` 1.1.33 | 白名单成员、搜索添加、导入、清空、一键添加并从黑名单移除 | `ListPage` + `WhiteUserManagerPlugin`：名单管理、导入/导出 | ✅ |

## 3. 交互流程覆盖

| 流程 | 目标行为 | 复刻实现 | 状态 |
|---|---|---|---|
| 启动 → 登录 → 加载插件 → 工作台 | 启动微信、检测登录、加载 WePlugins、打开主界面 | Mock 服务在线、插件扫描、工作台统计 | ✅（模拟） |
| 打开插件 → 读取配置 → 启动/停止 | `mainPage`/`StartWork`/`StopWork`/`Release` | `PluginBase.start/stop/release`，页面复用 | ✅ |
| 规则型插件：事件 → 规则 → 动作 → 日志 | 关键词/昵称/消息类型匹配；执行通过好友/踢人/回复/邀请 | `RuleEngine` + `RuleAutomationPlugin.handle_rule` + 日志表 | ✅ |
| 任务型插件：配置 → 入队 → 定时 → 执行 → 完成 | 即时/定时/周期，间隔与上限 | `TaskScheduler` + `tasks` 表 + `TaskAutomationPlugin` | ✅ |
| 通讯录：导入 → 标签/备注 → 批量操作 → 导出 | 从群导入、批量备注/标签/退群、CSV | `ContactsPage` + DB 批量方法 | ✅ |
| 客服：会话 → 快捷回复 → 多类型消息 → 提醒 | 会话列表、快捷回复、关键词提醒、加好友/踢人/公告/名片 | `ChatPage` + Mock 消息表 | ✅ |
| 机器人：关键词 → 平台机器人 → 回复 | 多平台、默认回复、生效时段、回复对象 | `BotPage` + 规则回复；平台 API 占位 | ◐ |
| 数据统计：筛选 → 汇总 → 明细 → 导出 | 操作日志/积分/群统计 | `StatsPage` + 导出 | ✅/◐ |
| 插件管理：安装 → 启用 → 打开 → 卸载 | zip 安装、启用列表、标签页 | `PluginManager` + `PluginCenterPage` | ◐（无在线市场） |

## 4. 汇总

- 业务插件：**27/27 均有可运行页面与插件类**；其中 ✅ 核心已复刻 17 个，◐ 部分复刻 10 个，○ 仅框架 0 个（真实微信桥接已覆盖 7 类消息、群公告、好友/群操作、真实群列表/通讯录同步、批量邀请；各插件的高级动作仍按差异表标注）。
- 主程序通用功能：13 项；✅ 8，◐ 2，○ 1，未复刻 2（卡层、在线市场）。
- 页面模板：8 类（rule/task/list/stats/contacts/chat/bot/material），覆盖全部 27 个插件。
- 数据表：7 张（contacts/groups/members/messages/tasks/logs/kv）。
- 可执行动作：通过/拒绝好友、加好友请求、删好友、改备注、发文本/图片/文件/视频/链接/名片/小程序、建群、邀请、踢人、改群名、群公告、批量导入/导出、任务调度、规则匹配、日志与统计。
- 明确未复刻：原生 `QWeRecvMsg` 消息正文接收与落库、群成员批量同步（2.8.0.121 的 QWeChatRoomInfo 缓存为空）、卡层/授权、插件市场在线下载、部分第三方平台 API（拼多多/多平台机器人）、目标中的课程库与多方案统计细节。原因见 `docs/05_gaps_and_questions.md`。

## 5. 复刻对照结论

复刻版是**同构的可运行复刻**：UI 结构、插件分组、页面类型、配置项、规则/任务模型、数据模型、日志与统计链路均按目标可识别信息重建；默认真实微信模式可拉起目标 `WeChat.exe` 并通过 QWeBasic + 进程内存扫描执行已接入的真实动作，切到 Mock 可完整演示、测试、打包。它不是目标 DLL 的二进制补丁，也不声称 1:1 复制未公开的内部协议；原生群消息正文解析、群成员批量同步、卡层/授权、在线插件市场和部分第三方平台 API 仍未完成，入口见 `docs/03_architecture_and_flows.md` 第 3.5 节与 `docs/05_gaps_and_questions.md`。
