# 差异、待确认项与后续开发入口

> 结论先行：当前交付是**可运行、可构建、可打包的同构复刻版**，不是目标程序二进制代码的逐字节重建。27 个业务插件与主程序壳、插件中心、工作台、设置、通讯录、客服、任务、统计、日志等均有实现；真实微信桥已覆盖 7 类消息、群公告、好友/群操作、真实群列表/通讯录同步、批量邀请和接受群邀请；群成员批量同步在 2.8.0.121 缓存为空时明确提示；卡层授权、在线插件市场、原生消息正文解析与目标内部私有协议仍未完成或未确认。下面逐项列出差异，不把猜测写成功能。

## 1. “全部复刻”的边界

| 维度 | 目标 | 当前复刻 | 差异原因 |
|---|---|---|---|
| 界面结构 | Qt5 主窗口、左侧分组、标签页、27 插件页 | PySide6 同构：侧栏/标签页/8 类页面模板 | 目标资源可从 PE 字符串/截图恢复，已重建 |
| 插件模型 | QPluginLoader + JSON 元数据 + IMainPageInterfacePro | `PluginManager` + `manifest.json` + `PluginBase`（等价生命周期） | 已重建 |
| 插件数量 | 27 个 DLL | 27 个可运行插件类 + 页面 | 全部有实现 |
| 业务动作 | 通过 WeCore.dll 操作真实微信 | 默认真实微信模式（QWeBasic 桥）执行 7 类消息、群公告、好友/群操作、真实群列表/通讯录同步、批量邀请、接受群邀请；Mock 可离线演示；`WeCoreAdapter` 保留 ctypes 骨架 | QWeBasic 的高层导出已接；WeCore 84 个导出仍需逐参数确认；群成员缓存为空时明确提示；原生消息正文接收尚未解析落库 |
| 规则/任务 | 各插件内部逻辑 + 定时/间隔 | `RuleEngine` + `TaskScheduler` 通用引擎 | 目标内部规则细节只从字符串可识别，无法逐条还原 |
| 卡层/授权 | `hmrjxc41.exe` + `.lic` | 无 | 二进制未解析，机制未知 |
| 插件市场 | `s.weituibao.com` 下载/更新 | 无 | 只识别到域名，无协议证据 |
| 版本适配 | 12 个 WeChatVersion 目录 | 无 | 目录内容与映射未解析 |
| 数据存储 | 目标自有配置/数据库 | 复刻版自有 SQLite/JSON | 目标存储格式未完全识别 |

## 2. 未识别或无法确认的功能（不得臆造）

| 编号 | 对象 | 已知事实 | 无法确认的部分 | 原因 |
|---|---|---|---|---|
| U-01 | `_card_layer_backup/hmrjxc41.exe` | 文件名、存在；可能为卡层/授权相关 | 运行方式、授权算法、与主程序通信协议 | 未做该 exe 的深度反编译；仅目录字符串 |
| U-02 | 12 个 888,832 字节 `.dat` 文件 | 文件名/大小；位于目标目录 | 格式、内容、用途（素材/版本/加密数据均可能） | 未识别容器格式，未解析 |
| U-03 | `s.weituibao.com` | 字符串出现 | 接口、鉴权、插件包格式、更新协议 | 未抓包，仅静态字符串 |
| U-04 | `WeCore.dll` 84 个导出 | 导出名可读（`SendMsg` 等） | 参数类型、返回值、调用约定、结构体布局、错误码 | 无头文件/PDB；仅 PE 导出表；复刻版改走已验证的 QWeBasic 高层导出 |
| U-05 | `QWeBasic.dll` / `QtUtils.dll` | QWeBasic 为 Qt 插件宿主基础库，已接 `Instance/StartWork/SendTextMsg/SetRoomAnnouncement` 及好友/群操作导出 | QWeBasicPrivate 内部实现、模型类、其余 2400+ 导出的完整语义 | 未逐一反编译；复刻版只绑定已验证签名 |
| U-06 | `WeChatVersion/` 12 个目录 | 目录名与版本号 | 每个版本适配的偏移/特征码/加载逻辑 | 未解析各目录 DLL/配置 |
| U-07 | 插件内部业务规则 | 每插件 UI 字符串、部分设置项 | 复杂分支、边界条件、真实执行顺序 | DLL 未完整反编译；静态字符串不能证明逻辑 |
| U-08 | 插件市场/云端素材 | 字符串“关键词回复/云端小竹子”等 | 云端 API、模型、计费、数据格式 | 无网络抓包/无账号 |
| U-09 | 卡层授权后的功能差异 | 主程序检查卡层 | 未授权时限制哪些功能、授权码算法 | 未运行目标；避免对真实微信环境做侵入测试 |
| U-10 | 目标数据库/日志格式 | 目标目录存在数据文件 | 表结构、字段、加密方式 | 未解析目标数据文件 |
| U-11 | 部分插件 UI 细节 | `WPPromotionTool` 无可读业务字符串；`WPRoomAddFriendMonitor` 仅“加群好友/刬删…”；`WPRoomAddFriendReporter` 仅乱码字符串 | 这些插件的真实页面控件、字段、流程 | DLL 字符串缺失或为乱码，无法确认；复刻版按同类插件模板实现，已标注 |
| U-12 | 托盘/自动更新/多开/崩溃上报 | 主程序可能具备 | 具体行为与触发条件 | 未在静态字符串中确认；复刻版仅实现基础关闭确认 |

## 3. 分插件差异（对应 `docs/02_feature_matrix.md` 的 ◐）

| 插件 | 已实现 | 未实现/差异 | 影响 |
|---|---|---|---|
| 素材库 WPCloudML | 分类/搜索/新增/删除/发送 | 关键词自动回复引擎、云端素材 API | 素材管理可用；自动回复需用机器人插件替代 |
| 机器人 WPPageChatBot | 平台/密钥/默认回复/生效时段/关键词规则/新好友回复 | 小竹子/云问/环信/奇智/图灵/吾来/追一/图片机器人真实 API；多方案/分时库/导入导出 | 本地规则回复可用；第三方平台需适配器 |
| 加群好友 WPPageAddFriend | 群/好友目标、每日上限、间隔、跳过已有、请求发送 | 微信号文件导入、重复用户确认弹窗 | 手工选择目标可用；批量文件导入待补 |
| 拼多多发单 WPPinDuoDuo | 链接、循环间隔、最大轮次、目标发送 | 拼多多平台登录/订单接口 | 仅演示任务流；真实发单需平台适配 |
| 社群裂变 WPPromotionTool | 海报/奖励/阶梯配置、入群积分、任务发送 | 真实海报生成、邀请链路追踪、阶梯自动结算 | 积分演示可用；完整裂变链路待补 |
| 踢私加好友 WPRoomAddFriendMonitor | 关键词/事件规则、管理员保护、警告并移出 | “私加”行为识别依赖真实消息元数据 | Mock 事件可演示；真实识别待接 |
| 监控加好友 WPRoomAddFriendReporter | 记录/移出规则 | 报表字段、导出格式、真实监控范围 | 基础记录可用 |
| 积分统计 WPRoomPointStatistic | 签到/发言/邀请积分、成员积分表、导出 | 多方案、时间段方案、邀请明细全量、排名公式 | 核心积分可用；复杂方案待补 |
| 群成员去重 WPRoomRepeatedMember | 重复阈值、间隔、移出规则 | 跨群重复识别算法、白名单联动 | Mock 逻辑可演示 |
| 数据统计 WPRoomStatistic | 汇总卡片、明细、CSV | 进群/退群/发言/邀请/会话/好友六类统计的完整口径与单群设置 | 本地数据统计可用；目标口径待校准 |
| SOP WPSOP | 模板/天数/时段/退订词、按天发送 | 可视化模板编辑、每天一次群公告、复制模板 | 基础 SOP 可用 |

## 4. 全局未实现（影响“真实可用”）

1. **真实微信桥接的剩余部分**：目标通过 32 位 Qt5/QWeBasic 操作微信 2.8.0.121；复刻版已实现 `bridge/WeToolBridge.cs`（C# x86，加载目标 QWeBasic.dll 与 Qt5 DLL，启动 `WeChat.exe`，回环 TCP JSON 协议）及 `NativeWeChatService`。已接：启动/登录检测、文本/图片/文件/视频/链接/名片/小程序消息、群公告、通过/添加/删除好友、修改备注、修改群名称、移出群成员、真实群列表/通讯录同步（直接扫描微信进程联系人树与群节点）、批量邀请入群、接受群邀请、原生事件回调入队。仍未接：
   - 原生 `QWeRecvMsg` 正文解析与消息落库（回调已能收事件，正文结构未绑定）；
   - 群成员批量同步：2.8.0.121 的 `QWeChatRoomInfo` / `GetAllMemberIdList` 缓存为空，接口返回空时 UI 明确提示，不伪造成功；
   - 支付/红包等；
   - 12 个 `WeChatVersion` 目录的版本适配；
   - 真实风控、异常码与重试策略。
2. **卡层/授权**：未复刻目标卡层；如商业分发需要授权，按第 6 节自建授权服务。
3. **插件市场**：无在线下载/更新；本地 zip 安装已实现。
4. **托盘/自动更新/多开**：未实现。
5. **目标皮肤/高 DPI 细节**：复刻版使用自有 QSS，布局接近但非像素级一致。
6. **真实数据迁移**：无目标数据导入工具；当前从种子数据开始。

## 5. 待确认项（需要你拍板）

| 编号 | 问题 | 默认处理（未确认时已采用） | 影响 |
|---|---|---|---|
| Q-01 | 复刻版最终要操作**真实微信**，还是只做同构演示/二次开发底座？ | 默认真实微信模式可运行；已提供 native 模式 32 位 QWeBasic 桥，扫码后可用 7 类消息、群/好友操作、真实群列表/通讯录同步与批量邀请；Mock 可离线演示 | 后续只剩原生消息正文解析、群成员批量同步和高级插件动作 |
| Q-02 | 目标微信版本固定 2.8.0.121，还是要兼容新版本？ | 默认按 2.8.0.121 记录，不绑定 | 影响版本适配层工作量 |
| Q-03 | 是否需要保留目标卡层/授权机制？ | 默认不复刻，改为无授权可运行 | 影响分发与商业授权 |
| Q-04 | 是否需要插件市场在线下载/更新？ | 默认仅本地 zip 安装 | 影响服务端与签名体系 |
| Q-05 | 机器人要接哪些平台（小竹子/图灵/环信/吾来/追一/云问/奇智）？ | 默认只做本地规则回复 | 影响第三方 SDK/API 工作 |
| Q-06 | 拼多多发单是否需要真实平台接口？ | 默认只做任务流演示 | 影响平台账号/接口合规 |
| Q-07 | 是否要求 UI 像素级 1:1（字体/间距/图标）？ | 默认同构布局 + 自有主题 | 影响 UI 还原投入 |
| Q-08 | 数据要从目标旧库迁移吗？ | 默认不迁移，提供 CSV 导入/导出 | 影响数据映射工作 |
| Q-09 | 交付形态：绿色 zip 够用，还是必须 MSI/EXE 安装包？ | 默认绿色 zip；安装包脚本未内置 | 影响打包流程 |
| Q-10 | 需要哪些插件优先做到“真实可用”？ | 27 个插件均有 Mock 可运行实现；真实动作按优先级深化 | 影响迭代排序 |

> 以上问题不阻塞当前版本运行；未确认项均按“默认处理”执行，并在代码/文档中标注，不臆造目标行为。

## 6. 后续开发入口

### 6.1 接真实微信

```text
bridge/WeToolBridge.cs            # C# x86，加载目标 QWeBasic.dll / Qt5 DLL
bridge/build_bridge.ps1           # 用 .NET Framework 4.0 csc 编译
app/core/native_bridge.py         # 回环 TCP 客户端，JSON 行协议
app/core/service.py
  class WeChatService(ABC)        # 统一接口
  class MockWeChatService         # 本地模拟实现
  class NativeWeChatService       # 真实微信桥服务
app/main.py                       # 按 settings 注入 service
data/settings.json                # wechat.service_mode = native
```

步骤：
1. 在“系统设置 → 微信与数据源”配置目标目录和桥路径；
2. 服务模式选 `native`，保存并重启；
3. 目标 `WeChat.exe` 启动后，在微信窗口扫码登录；
4. 用设置页测试 `filehelper` 文本，确认登录状态与发送；
5. 扩展 `bridge/WeToolBridge.cs` 的命令和 `NativeWeChatService` 的方法，补齐原生消息正文解析、群成员批量同步等剩余项。

### 6.2 新增插件

```text
app/plugins/<YourPlugin>/
  manifest.json   # id/name/version/group/ui/actions/settings_schema/order
  plugin.py       # class YourPlugin(RuleAutomationPlugin/TaskAutomationPlugin/...)
```

`PluginManager` 启动时自动扫描 `app/plugins/*/plugin.py`；外部插件放 `plugins/<id>/`，无需改主程序。

### 6.3 新增页面类型

```text
app/ui/pages/factory.py
  PAGE_FACTORIES = {"rule": RulePage, "task": TaskPage, ...}
```

新增类继承 `PageBase`，实现 `refresh()` 即可。

### 6.4 接入真实机器人/第三方

在 `app/plugins/WPPageChatBot/plugin.py` 增加 `PlatformAdapter` 接口：
```python
class PlatformAdapter(ABC):
    def reply(self, text: str, context: dict) -> str: ...
```
按平台实现 `XiaoZhuZiAdapter`、`TuringAdapter` 等，`PageChatBotPlugin.on_event` 调 `adapter.reply()`；密钥从 `settings` 读取，不硬编码。

### 6.5 自建授权（替代卡层）

- 服务端：`POST /api/license/activate` 返回签名许可证（Ed25519）；
- 客户端：启动校验签名 + 到期时间 + 机器码；
- 离线宽限 7 天；
- 代码入口：`app/main.py` 启动前检查，失败弹窗退出。

### 6.6 建议迭代顺序

1. 先定 Q-01（真实微信 vs 演示底座）；
2. 真实微信：先做 `WeCoreAdapter` 的登录/发消息/好友/群四个域，再接规则插件；
3. 演示底座：先补插件市场、托盘、自动更新；
4. UI：按目标截图做像素级校准；
5. 数据：目标旧库迁移工具 + CSV 模板；
6. 授权：自建 license 服务；
7. 打包：Inno Setup 安装包与自动更新。

## 7. 代码中的显式占位/待办位置

| 文件 | 位置 | 内容 |
|---|---|---|
| `app/core/service.py` | `WeCoreAdapter` | `ctypes` 加载与 12 个方法骨架；未接真实 DLL 时抛 `RuntimeError`，UI 提示切回 Mock |
| `app/plugins/WPPageChatBot/plugin.py` | 平台配置 | 平台名/密钥字段存在，真实 API 调用未实现 |
| `app/plugins/WPPinDuoDuo/plugin.py` | `execute_task` | 任务流与消息发送可用；平台订单接口未接 |
| `app/plugins/WPPromotionTool/plugin.py` | 海报/阶梯 | 配置与积分可用；海报生成/邀请追踪未实现 |
| `app/ui/pages/material_page.py` | 素材发送 | 文本素材可发；图片/文件素材类型字段预留 |
| `WeToolReplica.spec` | `datas` | 只打包 `assets` 与 `app/plugins`；新增资源需加入 |

> 这些占位均不影响当前版本启动、构建、打包与 27 插件页面浏览；它们是下一步开发的明确入口，不是隐藏的未完成崩溃点。
