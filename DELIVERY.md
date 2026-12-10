# WeTool Pro 复刻版 · 界面与交互重做交付说明

## 一、交付概览

本次按“原版 9.9.9 的排版和操作方式”重做主界面与核心工作台，保留现有真实微信桥接、群聊/联系人同步、插件页面和后端接口。重点改动是顶部栏、左侧导航、客服三栏、通讯录三栏、素材库和设置页的布局与可点击区域，不改变数据来源，不伪造群、联系人或消息。

## 二、原版参考依据

以目标目录中的实际程序为准，而不是旧官网截图：

| 来源 | 位置/证据 | 用途 |
|---|---|---|
| 原版主程序 | `目标任务\防封企业版\WeToolPro.exe`（3,523,104 字节） | 程序版本、启动画面、内嵌界面资源 |
| 内嵌界面截图 | `_analysis\orig_exe_png\007_600x416.png` 至 `015_600x416.png` | 真实 9.9.9 界面：007 功能页、008 客服、010 数据统计、011 好友去重、013 用户信息、015 敏感词 |
| 原版运行画面 | 原版启动画面 `SplashScreen/01.png`（542×408）及运行窗口抓取 | 深色左栏、浅色顶栏、蓝色选中态的颜色与比例 |
| 旧官网页面 | `_analysis\orig_web\main.png`（1200×830） | 仅作辅助参考；它是更早的 2.8.1 版式，不作为主依据 |

判定依据：原版 exe 内嵌 PNG 是该版本随程序发布的实际界面，比官网历史截图更接近用户看到的 9.9.9；本次按内嵌截图还原顶部浅灰栏、深色竖向导航、蓝色选中块、客服深色会话列和白色工作区。

## 三、改动模块

| 模块 | 改动 |
|---|---|
| `app/ui/main_window.py` | 顶部栏改为浅灰白品牌栏；移除顶部横向导航；增加 96px 深色左侧导航栏，9 个图标+中文标签按钮；账号卡显示 `ID`、`wxid`、在线状态；`open_side()` 统一管理页面切换与选中态 |
| `app/ui/theme.py` | 新增 `SideRail`、`TopBar`、`ChatSidebar`、`ChatSidebarHeader` 样式；左侧深蓝、选中蓝色块、浅色工作区、深色会话列；弹窗、搜索框、表格、按钮统一圆角/边框 |
| `app/ui/widgets.py` | 功能卡图标改为彩色圆角图标；新增统一搜索框、空状态、标签胶囊、工具栏样式 |
| `app/ui/home_page.py` | 功能大全改为 7 个分类页签 + 27 个插件卡片网格；搜索框、分类切换、卡片点击均可用；卡片尺寸和列数自适应窗口宽度 |
| `app/ui/pages/chat_page.py` | 客服页改为三栏：深色会话列、聊天区、快捷回复/提醒区；会话列可折叠为 58px；搜索实时过滤；无消息缓存时用真实同步的群/联系人填充会话列；标题显示真实群名/昵称 |
| `app/ui/pages/contacts_page.py` | 通讯录改为群聊/好友/标签三栏工作台；左侧筛选面板改为可滚动，避免小窗口按钮被裁切；群号显示去掉 `@chatroom` 后缀；群成员为空时明确提示而不是伪造 |
| `app/ui/pages/material_page.py` | 素材库改为列表优先的素材工作台：顶部新建素材/新建分类/刷新，筛选条（搜索、类别、类型、计数），主体素材表格，分页与编辑弹窗 |
| `app/main.py` | 统一 UI 字体加载，保证 Windows 中文正常显示；增加 `%LOCALAPPDATA%\WeToolProReplica\app.lock` 全局单实例锁，任何目录重复启动都会提示“程序已经在运行”，防止产生第二个 bridge |
| `app/core/database.py` | 保留并补充 seed 数据清理：真实同步后删除演示群/联系人，避免 10 个假群和 48 个假联系人混入真实数据 |
| `app/core/native_bridge.py` | 新增单 bridge 复用与状态文件：复用已有 `WeToolBridge.exe` 端口，按进程 PID/目标目录校验，避免第二份桥进程争抢 `DebugActiveProcess` 导致 `inner4C=0`；关闭窗口只 detach，不杀微信调试会话 |
| `app/core/service.py` | native 启动后自动同步群列表和通讯录；登录状态改由真实联系人数据 `has_contacts` 判定，首次扫码登录后自动补同步；群成员接口无数据时返回明确提示，不伪造成功 |
| `bridge/WeToolBridge.cs` | 修复“顶部显示在线但发送失败”：启动时用真实微信主窗口 PID 执行 `CWeDebug::Attach`；发送/群操作前用联系人树证明登录并把登录状态同步到 QWeBasic；桥接 RunLoop 增加 `QCoreApplication::processEvents`，让 QWeBasic 的发送队列真正落到微信，仍保留失败关闭；状态新增 `debug_attached`、`bridge_pid`、`has_contacts` |
| `tests/test_ui_shell.py` | 新增 5 项 UI 回归：导航、品牌/账号、客服折叠、通讯录搜索、客服搜索 |

## 四、逐屏界面与操作路径

### 1. 主框架

- 顶部：`WeTool 企业版` 品牌名 + `专业的微信辅助工具管理平台` 副标题；右侧“联系客服”按钮和账号卡（ID、wxid、微信在线）。
- 左侧：96px 深色导航，依次为功能大全、客服、通讯录、群发、加群好友、僵尸粉、社群裂变、素材库、基础设置。
- 点击：每个导航按钮点击切换页面，选中项显示蓝色块；重复点击当前页不会重建数据。
- 右下角本地状态：`本地 / 真实微信`，与顶部账号卡状态一致。

### 2. 功能大全

- 顶部 7 个分类页签：全部、好友、群、消息、客服、通用功能、其它。
- 搜索框按插件名称/描述实时过滤；分类切换与搜索可以叠加。
- 27 个插件卡片：图标在上、名称和一句话说明在下；点击卡片打开对应插件页，并同步左侧选中态。
- 卡片列数随窗口宽度自适应；固定高度避免文字把网格撑歪。

### 3. 客服

- 左列：深蓝色会话栏，顶部 `≡ 收起微信号列表` 按钮可折叠到 58px，再点恢复 262px。
- 搜索框：输入用户/群名称或 wxid 实时筛选；清空按钮恢复全部。
- 选中会话：右侧显示聊天标题、缓存消息数、消息气泡；没有缓存时显示“本地暂无消息记录”。
- 右列：快捷回复、提醒设置等页签可切换；快捷回复支持搜索、添加、点击填入。
- 底部输入框、发送、表情/图片/文件按钮保留；发送仍走原 service 接口。

### 4. 通讯录

- 左栏：群聊/好友/标签切换；搜索、标签筛选、群人数下限、只看有成员数据、清空筛选。
- 中栏：当前列表、全选/批量模式、搜索当前列表；群列表第二行显示群号（已去掉 `@chatroom`）。
- 右栏：群详情（群名、wxid、成员数、公告、管理按钮）或好友详情/标签详情。
- 操作：同步群列表、同步通讯录、管理群、自动标签规则均可点击；左侧筛选面板可滚动，窗口较小时按钮不被裁切。
- 群成员：当前微信 2.8.0.121 未返回成员数据时，详情和同步按钮显示明确提示，不虚构成员。

### 5. 群发 / 加群好友 / 僵尸粉 / 社群裂变

- 顶部统一为插件页头：图标、名称、版本号、一句话说明、状态点和“启动/保存”按钮。
- 表单区：发送设置、任务内容、发送对象、执行方式、任务队列；按钮和输入框保持原功能。
- 点击“创建任务/保存设置”走原 scheduler/service；空队列有表头，不伪造任务。

### 6. 素材库

- 顶部操作：新建素材、新建分类、刷新。
- 筛选条：搜索标题/关键词、类别下拉、类型下拉、当前条数。
- 主体：素材表格（标题、类型、分类、关键词、更新时间、操作），底部页码、每页条数和编辑选中/删除/上一页/下一页。
- 新建/编辑使用弹窗；空列表显示“没有搜索到相关记录”的空状态。

### 7. 基础设置

- 分区：通用设置、微信与数据源、连接测试。
- 可切换服务模式（native/mock）、填写目标目录/桥接路径、测试连接、保存。
- 连接测试结果直接显示微信 PID、登录昵称、wxid 或明确错误，不做假成功。

### 8. 弹窗与反馈

- 统一使用白底深字 QSS；信息、警告、确认、输入对话框均保持可读。
- 危险操作（删除分类/群、批量移除）使用确认对话框；失败信息显示后端返回原因。

## 五、真实数据与后端保留

- 保留 `NativeWeChatService`、`WeToolBridge`、SQLite 数据库和全部插件接口。
- 实测真实微信：`connected=True`，昵称 `tqc****`，wxid `wxid_****`，WeChat PID `****`。
- 群列表同步：`486` 个真实群；通讯录同步：`1189` 位真实联系人；SQLite 落库同为 `486 / 1189`。
- 启动时自动同步；首次运行仍可用 Mock 模式完整演示。
- 未新增任何伪造群、联系人或消息；演示 seed 数据在真实同步后被清理。
- 群成员接口：当前微信版本不返回成员数据，界面显示提示；不把 0 人伪装成成功。

## 六、验证结果

### 自动化测试

```text
python -m compileall -q app tests
通过

python -m unittest discover -s tests -v
Ran 23 tests in 1.964s
OK (skipped=2)
```

- 21 项通过；2 项真实桥集成测试默认跳过（设置 `WETOOL_RUN_NATIVE_TESTS=1` 可跑 native 4 项）；新增“状态以联系人数据为准”回归。
- UI 回归 5/5 通过：导航、品牌/账号、客服折叠、通讯录搜索、客服搜索。

### 真实环境冒烟

```text
python _analysis/native_ui_smoke.py
plugin_errors []
status connected=True nickname=tqc**** wxid=wxid_**** pid=****
sync_groups {'ok': True, 'count': 486}
sync_contacts {'ok': True, 'count': 1189}
db_counts 486 1189
```

真实发送链路验证：

```text
NativeBridge.send_text("filehelper", "WeTool 复刻版发送测试")
{"ok": true, "message": "已提交文本消息"}
```

实际微信“文件传输助手”已收到该测试消息。发送前已自动完成真实微信登录态同步，不再出现“顶部在线但发送被未登录拦截”。

截图已生成：

- `_analysis/native_ui.png`：通讯录三栏
- `_analysis/native_ui_chat.png`：客服三栏（真实群会话）
- `_analysis/native_ui_home.png`：功能大全
- `_analysis/wechat_after_send.png`：真实微信“文件传输助手”中已出现发送测试消息
- `_analysis/ui_home.png`、`ui_chat.png`、`ui_contacts.png`、`ui_send.png`、`ui_add_friend.png`、`ui_zombie.png`、`ui_fission.png`、`ui_material.png`、`ui_settings.png`：9 个导航页面逐屏截图

### 打包

```text
powershell -ExecutionPolicy Bypass -File build.ps1 -Clean
powershell -ExecutionPolicy Bypass -File package.ps1 -SkipBuild
```

| 产物 | 说明 |
|---|---|
| `release\WeToolPro-Replica-win64.zip` | 可直接分发的 Windows x64 运行包（含 `DELIVERY.md` 中文交付说明，约 49.9 MB） |
| `release\WeToolPro-Replica-src.zip` | 源码包（约 688 KB） |
| `dist\WeToolPro-Replica\WeToolPro-Replica.exe` | 2,416,142 字节 |
| `dist\WeToolPro-Replica\_internal\bridge\WeToolBridge.exe` | 46,592 字节 |

## 七、已知边界

- 真实微信桥只支持 32 位微信 2.8.0.121 目标栈；其他版本需切换 Mock 或适配桥接。
- 客服页目前展示本地缓存消息；没有消息缓存时用真实群/联系人填充会话列，不会生成假聊天记录。
- 群成员读取受微信版本限制；界面已明确提示，不影响群列表和通讯录同步。
- 首屏使用系统字体；Windows 正常，若在无中文字库的容器中截图可能出现方块，这是字体环境问题，不是 UI 布局问题。

## 八、可直接开始用的下一步

1. 解压 `release\WeToolPro-Replica-win64.zip` 到新目录。
2. 运行 `WeToolPro-Replica.exe`。
3. 进入“基础设置”，确认目标目录指向 `目标任务\防封企业版`，点击“测试连接”。
4. 回到“通讯录”点击“同步群列表”“同步通讯录”，确认显示 `486` 个群、`1189` 位联系人。
5. 按原版操作路径使用：左侧导航切换 → 功能大全分类/搜索 → 客服会话 → 通讯录三栏筛选 → 群发/加群好友任务。

## 九、GitHub 发布与一键更新

项目已发布到公开仓库 `https://github.com/WYYKK66/WeToolReplica`，并加入 `.github/workflows/release.yml`、`updater.ps1`、`更新.cmd` 和 `VERSION`。使用方式：

1. 客户端双击运行包内的 `更新.cmd`，脚本会读取 GitHub 最新 Release、下载并替换程序文件，保留 `data` 数据库和设置。
2. 发布新版本：修改代码后执行 `git tag v3.5.3 && git push origin v3.5.3`；GitHub Actions 会自动构建并上传 `WeToolPro-Replica-win64.zip`、`WeToolPro-Replica-src.zip`。
3. 本地手动构建：`powershell -ExecutionPolicy Bypass -File build.ps1 -Clean`，再执行 `package.ps1 -SkipBuild`。
4. 详细命令见 `README.md` 的“GitHub 发布与一键更新”一节。

