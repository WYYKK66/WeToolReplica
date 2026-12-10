# 依赖与静态证据清单

> 本文件记录目标应用的可复核事实、分析产物位置与工具边界。所有结论以 PE 结构、导出表、字符串、JSON 配置与目录清单为依据；不包含未验证的推断。

## 1. 目标路径与版本

| 项目 | 值 |
|---|---|
| 目标目录 | `D:\大肥鱼的任务栏\完整复刻2\目标任务\防封企业版` |
| 主程序 | `WeToolPro.exe` |
| 主程序大小 | 3,523,104 bytes |
| 主程序格式 | PE32 Intel i386 GUI，image base `0x400000` |
| 主程序 SHA-256 | `76346985a99757d2bdc6e126111e328158471b4f0568ae476e5014475d82aae4` |
| 微信客户端 | `WeChat\WeChat.exe`，版本 2.8.0.121 |
| 插件目录 | `WePlugins\`，27 个 DLL + JSON + 深/浅图标 |
| 版本适配目录 | `WeChatVersion\`，12 个：2.6.8.65/68、2.7.1.65/74/78/82/85/88、2.8.0.111/112/116/121 |
| 核心 DLL | `WeCore.dll`（84 exports）、`QWeBasic.dll`、`QtUtils.dll`、`QZXing2.dll` |
| 卡层 | `_card_layer_backup\hmrjxc41.exe` 26,249,216 bytes + `hmrjxc41.exe.lic` 36 bytes |
| 数据文件 | 12 个 888,832-byte `*.dat` + `nsUninstall.dat` 764 bytes |
| 插件配置 | `plugin_config_dev.json`，27 个插件条目 |

## 2. 主程序可识别结构

- 导入 Qt5：`Qt5Core.dll`、`Qt5Gui.dll`、`Qt5Widgets.dll`、`Qt5Network.dll`、`Qt5Sql.dll`、`Qt5WebEngine*`、`Qt5WebSockets.dll`、`Qt5WinExtras.dll`；
- 插件机制：`QPluginLoader`、`QFactoryLoader`、`WeTool.QWePlugins.IMainPageInterface` / `IMainPageInterfacePro`；
- 壳对象：`CPluginCenter`、`CPluginContainer`、`CPluginData`、`CPluginGroup`、`CPluginItem`、`CPluginOperation`、`CWePluginMgrPage`、`CWePluginWrap`；
- 状态键：`WPPagePluginMgr.installed_plugin_list`、`enabled_plugin_list`、`tab_plugin_list`；
- 启动/升级：`CheckUpdate`、`Download`、`WeToolProSetup`、`Zip/7z.exe`；
- 卡层：`_card_layer_backup`、`hmrjxc41`。

### 2.1 WeCore.dll 84 导出（按域）

| 域 | 导出（示例） |
|---|---|
| 登录/进程 | `IsWeChatLogin`、`LaunchWeChat`、`WeChatLoginWnd`、`WeChatPid`、`Logout`、`QueryQRCode` |
| 消息 | `SendMsg`、`ForwardMsg`、`RevokeMsg`、`GetChatRoomMsg`、`GetFavItemMsg`、`SendMsgToFriend` |
| 好友 | `AcceptFriend`、`AddFriend`、`DeleteFriend`、`ModifyAddFriendMsg`、`SetRemark`、`RequestUserDetail` |
| 群 | `AddNewRoom`、`InviteToRoom`、`DelRoomMember`、`SetRoomName`、`SetRoomAnnouncement`、`GetRoomInfo` |
| 调度 | `IWork::Append`、`IWork::Do`、`IWork::Next`、`IWork::SetDelayTime`、`IWork::SetSendMsgInterval` |
| 其他 | 版本/状态/日志/工具函数 |

> 导出名来自 `dumpbin /exports`/PE 导出表。参数类型、返回值与结构体布局未确认；`WeCoreAdapter` 只按名称绑定，不能视为可用实现。

## 3. 27 个插件元数据（目标原值）

| ID | 名称 | 版本 | 分组 | 目标描述（JSON 摘要） |
|---|---|---|---|---|
| WPAcceptNewFriend | 接受新好友 | 2.0.36 | 好友 | 收到加好友请求时自动通过验证 |
| WPBlackUserManager | 黑名单 | 1.1.33 | 通用功能（不可停用/移除） | 被自动踢出的群成员自动进入黑名单 |
| WPCloudML | 素材库 | 1.0.25 | 消息 | 常用内容创建为云端素材，一键调用 |
| WPContactManager | 通讯录 | 2.0.42 | 通用功能（不可停用/移除） | 群/好友打标签、备注、导出等批量化操作 |
| WPMsgForward | 多群转发 | 1.0.48 | 消息 | 指定群内对象发言同步转发至其他群 |
| WPOperationLog | 操作日志 | 1.1.33 | 通用功能（不可停用/移除） | 操作日志查询 |
| WPPageAddFriend | 加群好友 | 2.0.46 | 好友 | 向群成员批量发送加好友验证 |
| WPPageChatBot | 机器人 | 2.1.55 | 消息 | 关键词回复 + 云端 AI 机器人客服 |
| WPPageChatMsg | 客服 | 2.0.52 | 消息 | 会话爬楼模式，客服快捷回复 |
| WPPageSendMsg | 群发 | 2.0.51 | 消息 | 群/好友批量消息、群公告、定时发送 |
| WPPageZoombe | 僵尸粉 | 1.2.33 | 好友 | 零打扰检测僵尸粉，批量删除 |
| WPPinDuoDuo | 拼多多发单 | 1.2.33 | 其它 | 自动循环发送拼多多推广链接 |
| WPPromotionTool | 社群裂变 | 1.0.31 | 其它 | 招生/引流/涨粉/获客 |
| WPReplyNewFriend | 新好友应答 | 3.0.34 | 好友 | 新好友自动发送消息 |
| WPRoomAcceptInvite | 接受群邀请 | 1.1.33 | 群 | 自动接受群邀请链接 |
| WPRoomAddFriendMonitor | 踢私加好友 | 1.1.33 | 群 | 钓鱼号监测口令后自动踢人 |
| WPRoomAddFriendReporter | 监控加好友 | 1.1.33 | 群 | 登录号作为钓鱼号，监测加好友并通知群主 |
| WPRoomInviteBatch | 批量群邀请 | 1.1.34 | 群 | 批量向好友发送群邀请 |
| WPRoomInviteKeyword | 关键词拉群 | 1.2.33 | 群 | 暗号入群，关键词触发群邀请 |
| WPRoomPointStatistic | 积分统计 | 1.0.29 | 群 | 签到/邀请/发言/自定义积分 |
| WPRoomProtectName | 群名守护 | 1.0.34 | 群 | 防止群名被篡改 |
| WPRoomRemoveMember | 自动踢人 | 2.2.33 | 群 | 条件触发自动踢人 |
| WPRoomRepeatedMember | 群成员去重 | 1.1.35 | 群 | 识别多群同一用户并批量踢出 |
| WPRoomStatistic | 数据统计 | 2.0.40 | 群 | 活跃/邀请/入群/好友/会话统计 |
| WPRoomWelcomeNewMember | 欢迎新人 | 1.2.32 | 群 | 新人进群自动欢迎 |
| WPSOP | SOP计划 | 1.0.34 | 其它 | 阶段性标准群发计划 |
| WPWhiteUserManager | 白名单 | 1.1.33 | 通用功能（不可停用/移除） | 白名单免疫踢人并协助口令踢人 |

完整机器可读清单：`复刻任务/_analysis/catalog.txt`（59 行，含每个 DLL 的文件清单与 27 条 JSON 元数据）。

## 4. 插件 UI 字符串证据

- `复刻任务/_analysis/PLUGIN_UI_NOTES.md`：按插件整理的 737 行真实 UI 文案（按钮、提示、表头、校验信息），是复刻页面文案与字段名的主要依据；
- `复刻任务/_analysis/dump_log.json`：每个插件 DLL 的字符串数量/来源摘要；
- `复刻任务/_analysis/strings_plugins/`：各插件字符串导出；
- `复刻任务/_analysis/strings_core/`：主程序/核心 DLL 字符串导出；
- `复刻任务/_analysis/config_summary.txt`：`plugin_config_dev.json` 的 27 条配置摘要。

### 4.1 各插件字符串密度（目标 DLL 可读字符串数）

```text
WPAcceptNewFriend 27    WPBlackUserManager 13   WPCloudML 7
WPContactManager 49     WPMsgForward 50         WPOperationLog 7
WPPageAddFriend 10      WPPageChatBot 79        WPPageChatMsg 55
WPPageSendMsg 63        WPPageZoombe 13         WPPinDuoDuo 4
WPPromotionTool 0       WPReplyNewFriend 4      WPRoomAcceptInvite 3
WPRoomAddFriendMonitor 2  WPRoomAddFriendReporter 1  WPRoomInviteBatch 11
WPRoomInviteKeyword 9   WPRoomPointStatistic 37 WPRoomProtectName 6
WPRoomRemoveMember 23   WPRoomRepeatedMember 13 WPRoomStatistic 43
WPRoomWelcomeNewMember 5 WPSOP 26              WPWhiteUserManager 13
```

> `WPPromotionTool` 为 0 条可读业务字符串；`WPRoomAddFriendMonitor`/`Reporter` 只有 1-2 条且包含乱码（`刬删删删删删`）。这三者的 UI 细节无法从字符串确认，复刻版按同类模板实现并在差异表标注。

## 5. 目标依赖清单

| 类别 | 文件/目录 |
|---|---|
| Qt5 | `Qt5Core.dll`、`Qt5Gui.dll`、`Qt5Widgets.dll`、`Qt5Network.dll`、`Qt5Sql.dll`、`Qt5WebEngine*.dll`、`Qt5WebSockets.dll`、`platforms/`、`imageformats/`、`styles/`、`translations/` |
| 微信 | `WeChat/WeChat.exe`、`WeChat/WeChatWin.dll`（2.8.0.121） |
| 核心 | `WeCore.dll`、`QWeBasic.dll`、`QtUtils.dll`、`QZXing2.dll` |
| 版本层 | `WeChatVersion/2.6.8.65` … `2.8.0.121`（12 个） |
| 插件 | `WePlugins/<id>/<id>.dll` + `<id>.json` + `icon_normal/` + `icon_light/` |
| 市场/更新 | `s.weituibao.com`（字符串） |
| 卡层 | `_card_layer_backup/hmrjxc41.exe`、`hmrjxc41.exe.lic` |
| 运行库 | VC++ 2015-2022、`log4cxx.dll`、`libeay32.dll`/`ssleay32.dll`（OpenSSL 1.0.x） |
| 压缩 | `Zip/7z.exe` |

## 6. 复刻版依赖

| 依赖 | 版本 | 用途 |
|---|---|---|
| Python | 3.11+（本机 3.14.7） | 运行时 |
| PySide6 | 6.12.1 | Qt Widgets UI |
| PyInstaller | 6.22.3 | Windows onedir 打包 |
| SQLite | Python 标准库 | 本地数据 |
| 标准库 | json/csv/ctypes/socket/threading/uuid/dataclasses | 配置、导入导出、桥客户端、调度 |
| .NET Framework | 4.0（Windows 自带 csc.exe） | 编译 `bridge/WeToolBridge.exe`（x86） |
| 目标 QWeBasic.dll / Qt5 DLL / WeChat.exe | 目标目录原样 | native 模式真实微信桥接，不随复刻版分发 |

无网络请求、无微信客户端、无目标 DLL 依赖即可运行 Mock 模式。native 模式需要目标 `防封企业版` 目录中的 `QWeBasic.dll`、Qt5 DLL 与 `WeChat\WeChat.exe`；桥接只调用目标现有导出，不修改客户端文件。

## 7. 分析产物索引

| 路径 | 内容 |
|---|---|
| `_analysis/catalog.py` / `catalog.txt` | 27 插件元数据、文件清单、版本 |
| `_analysis/config_summary.txt` | `plugin_config_dev.json` 摘要 |
| `_analysis/PLUGIN_UI_NOTES.md` | 737 行 UI 文案证据 |
| `_analysis/dump_log.json` | 字符串导出统计 |
| `_analysis/strings_core/` | 主程序/核心 DLL 字符串 |
| `_analysis/strings_plugins/` | 27 插件字符串 |
| `_analysis/icons/` | 从目标插件目录提取的图标 |
| `_analysis/packaged_main.png` | 打包版运行截图 |

## 8. 工具与限制

- 使用 REA（Ghidra provider）读取 PE、导出表、字符串、反汇编片段；未对 `WeCore.dll` 做完整反编译（无 PDB/头文件，参数签名不可靠）；
- 目标主程序为 32 位 Qt5，复刻版为 64 位 Python/PySide6，二者不二进制兼容，只做行为/界面同构；
- 目标插件 DLL 未加载运行；所有插件行为来自导出/字符串/JSON/配置与同类产品常识，不声称逐条还原内部逻辑；
- 卡层 `hmrjxc41.exe`、12 个 `.dat`、`s.weituibao.com` 协议未解析，原因见 `docs/05_gaps_and_questions.md` 第 2 节。
