"""Global settings page."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

from app.core.native_bridge import BridgeError, NativeBridge
from app.core.paths import data_dir, default_bridge_path, default_target_root
from app.ui.widgets import Card


class SettingsPage(QWidget):
    def __init__(self, context, parent: QWidget | None = None):
        super().__init__(parent)
        self.context = context
        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)
        title = QLabel("系统设置")
        title.setStyleSheet("font-size:20px; font-weight:700;")
        root.addWidget(title)

        general = Card("通用设置")
        form = QFormLayout()
        form.setSpacing(8)
        self.auto_login = QCheckBox("启动时自动登录")
        self.startup = QCheckBox("开机自动启动")
        self.group_msg_abnormal = QCheckBox("群消息异常提醒")
        self.auto_clean = QCheckBox("自动清理聊天记录")
        self.clean_days = QSpinBox()
        self.clean_days.setRange(1, 365)
        self.clean_types = QLineEdit()
        form.addRow("", self.auto_login)
        form.addRow("", self.startup)
        form.addRow("", self.group_msg_abnormal)
        form.addRow("", self.auto_clean)
        form.addRow("保留天数", self.clean_days)
        form.addRow("清理类型", self.clean_types)
        general.add_layout(form)
        root.addWidget(general)

        wechat = Card("微信与数据源")
        wf = QFormLayout()
        wf.setSpacing(8)
        self.version = QLineEdit()
        self.auto_launch = QCheckBox("自动启动微信")
        self.service_mode = QComboBox()
        self.service_mode.addItem("本地模拟（无需微信）", "mock")
        self.service_mode.addItem("真实微信（32 位 QWeBasic 桥）", "native")
        self.service_mode.addItem("WeCore 适配器（实验，需自行提供 DLL）", "wecore")
        self.target_root = QLineEdit()
        self.target_root.setPlaceholderText(str(default_target_root()))
        target_row = QHBoxLayout()
        target_row.addWidget(self.target_root, 1)
        target_browse = QPushButton("选择目录")
        target_browse.setObjectName("Ghost")
        target_browse.clicked.connect(self._browse_target)
        target_row.addWidget(target_browse)
        target_wrap = QWidget()
        target_wrap.setLayout(target_row)
        target_row.setContentsMargins(0, 0, 0, 0)
        self.bridge_path = QLineEdit()
        self.bridge_path.setPlaceholderText(str(default_bridge_path()))
        bridge_row = QHBoxLayout()
        bridge_row.addWidget(self.bridge_path, 1)
        bridge_browse = QPushButton("选择程序")
        bridge_browse.setObjectName("Ghost")
        bridge_browse.clicked.connect(self._browse_bridge)
        bridge_row.addWidget(bridge_browse)
        bridge_wrap = QWidget()
        bridge_wrap.setLayout(bridge_row)
        bridge_row.setContentsMargins(0, 0, 0, 0)
        wf.addRow("微信版本", self.version)
        wf.addRow("", self.auto_launch)
        wf.addRow("服务模式", self.service_mode)
        wf.addRow("目标应用目录", target_wrap)
        wf.addRow("32 位桥接程序", bridge_wrap)
        wechat.add_layout(wf)
        root.addWidget(wechat)

        real = Card("真实微信连接测试", "先在微信窗口扫码登录；桥接只调用目标中的 QWeBasic，不修改客户端")
        rf = QFormLayout()
        rf.setSpacing(8)
        self.test_target = QLineEdit()
        self.test_target.setPlaceholderText("目标 wxid（如 filehelper）或群 wxid（如 123@chatroom）")
        self.test_text = QLineEdit("复刻版桥接测试")
        self.test_output = QTextEdit()
        self.test_output.setReadOnly(True)
        self.test_output.setMinimumHeight(92)
        test_buttons = QHBoxLayout()
        status_button = QPushButton("查询状态")
        status_button.setObjectName("Secondary")
        status_button.clicked.connect(self._test_status)
        send_button = QPushButton("发送测试消息")
        send_button.setObjectName("Primary")
        send_button.clicked.connect(self._test_send)
        login_button = QPushButton("打开微信登录窗口")
        login_button.setObjectName("Ghost")
        login_button.clicked.connect(self._open_wechat)
        test_buttons.addWidget(status_button)
        test_buttons.addWidget(send_button)
        test_buttons.addWidget(login_button)
        test_buttons.addStretch(1)
        rf.addRow("测试目标", self.test_target)
        rf.addRow("测试内容", self.test_text)
        rf.addRow("", test_buttons)
        rf.addRow("结果", self.test_output)
        real.add_layout(rf)
        root.addWidget(real)

        actions = QHBoxLayout()
        save = QPushButton("保存设置")
        save.setObjectName("Primary")
        save.clicked.connect(self._save)
        open_data = QPushButton("打开数据目录")
        open_data.setObjectName("Secondary")
        open_data.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_dir()))))
        actions.addWidget(save)
        actions.addWidget(open_data)
        actions.addStretch(1)
        root.addLayout(actions)

        about = Card("关于")
        about.add(QLabel("WeTool Pro 复刻版 · 基于目标应用静态分析的可运行重建\n"
                         "默认真实微信模式；通过 32 位 QWeBasic 桥连接目标安装，也可切换本地模拟服务离线演示。\n"
                         "插件框架、界面布局与配置结构与目标应用保持一致，便于继续开发。"))
        root.addWidget(about)
        root.addStretch(1)
        self.load()

    def load(self) -> None:
        g = self.context.settings.get("general", {})
        w = self.context.settings.get("wechat", {})
        self.auto_login.setChecked(bool(g.get("auto_login", True)))
        self.startup.setChecked(bool(g.get("startup", False)))
        self.group_msg_abnormal.setChecked(bool(g.get("group_msg_abnormal", False)))
        self.auto_clean.setChecked(bool(g.get("auto_clean", False)))
        self.clean_days.setValue(int(g.get("clean_days", 7)))
        self.clean_types.setText("，".join(g.get("clean_types", [])))
        self.version.setText(w.get("version", "2.8.0.121"))
        self.auto_launch.setChecked(bool(w.get("auto_launch", True)))
        target_text = str(w.get("target_root", "") or "").strip()
        saved_target = Path(target_text) if target_text else default_target_root()
        if not saved_target.exists():
            saved_target = default_target_root()
        self.target_root.setText(str(saved_target))
        bridge_text = str(w.get("bridge_path", "") or "").strip()
        saved_bridge = Path(bridge_text) if bridge_text else default_bridge_path()
        if not saved_bridge.exists():
            saved_bridge = default_bridge_path()
        self.bridge_path.setText(str(saved_bridge))
        idx = self.service_mode.findData(w.get("service_mode", "mock"))
        self.service_mode.setCurrentIndex(max(0, idx))

    def _save(self) -> None:
        from app.core.rules import split_keywords
        self.context.settings.set("general", {
            "auto_login": self.auto_login.isChecked(),
            "startup": self.startup.isChecked(),
            "group_msg_abnormal": self.group_msg_abnormal.isChecked(),
            "auto_clean": self.auto_clean.isChecked(),
            "clean_days": self.clean_days.value(),
            "clean_types": split_keywords(self.clean_types.text()),
            "friend_dedupe": True,
        })
        self.context.settings.set("wechat", {
            "version": self.version.text().strip(),
            "auto_launch": self.auto_launch.isChecked(),
            "service_mode": self.service_mode.currentData(),
            "target_root": self.target_root.text().strip(),
            "bridge_path": self.bridge_path.text().strip(),
            "bridge_timeout": int(self.context.settings.get("wechat.bridge_timeout", 25) or 25),
        })
        QMessageBox.information(self, "已保存", "系统设置已保存；服务模式变更在重启应用后生效。")

    # ------------------------------------------------------------------ real bridge test
    def _browse_target(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择目标任务目录", str(default_target_root()))
        if path:
            self.target_root.setText(path)

    def _browse_bridge(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择 32 位桥接程序", str(default_bridge_path().parent),
                                              "Executable (*.exe)")
        if path:
            self.bridge_path.setText(path)

    def _make_test_bridge(self) -> NativeBridge:
        target = self.target_root.text().strip() or str(default_target_root())
        bridge = self.bridge_path.text().strip() or str(default_bridge_path())
        return NativeBridge(Path(bridge), Path(target))

    def _test_status(self) -> None:
        bridge = self._make_test_bridge()
        try:
            bridge.start()
            bridge.start_work()
            status = bridge.status()
            self.test_output.append(f"状态：{status}")
        except BridgeError as exc:
            self.test_output.append(f"错误：{exc}")
        finally:
            bridge.stop()

    def _open_wechat(self) -> None:
        bridge = self._make_test_bridge()
        try:
            bridge.start()
            bridge.start_work()
            bridge.open_wechat()
            self.test_output.append("已请求打开微信登录窗口；请在微信窗口扫码。")
        except BridgeError as exc:
            self.test_output.append(f"错误：{exc}")
        finally:
            bridge.stop()

    def _test_send(self) -> None:
        target = self.test_target.text().strip()
        text = self.test_text.text().strip()
        if not target or not text:
            self.test_output.append("错误：测试目标和内容不能为空")
            return
        bridge = self._make_test_bridge()
        try:
            bridge.start()
            bridge.start_work()
            status = bridge.status()
            if not status.get("connected"):
                self.test_output.append(f"未登录：{status.get('detail', '')}")
                return
            result = bridge.send_text(target, text)
            self.test_output.append(f"发送：{result}")
        except BridgeError as exc:
            self.test_output.append(f"错误：{exc}")
        finally:
            bridge.stop()
