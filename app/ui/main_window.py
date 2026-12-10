"""Main window: original WeTool 9.9.9 shell (top nav + left rail + page stack)."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal, QSize, QPointF, QRectF
from PySide6.QtGui import QCloseEvent, QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton,
    QScrollArea, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from app.core.paths import bundle_root
from app.ui.home_page import HomePage
from app.ui.settings_page import SettingsPage
from app.ui.theme import COLORS
from app.ui.widgets import Card, EmptyState, PluginIcon


ASSET_ROOT = bundle_root() / "assets" / "orig_icons"


def _icon(name: str, size: int = 24) -> QIcon:
    path = ASSET_ROOT / name
    if path.exists():
        return QIcon(str(path))
    return QIcon()


def _rail_icon(key: str, size: int = 56) -> QIcon:
    """Original 9.9.9-style white outline icons for the dark icon rail."""
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(QColor("#D6E2F4"), 3.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    if key == "home":
        p.drawPolyline(QPolygonF([QPointF(9, 27), QPointF(28, 9), QPointF(47, 27)]))
        p.drawRoundedRect(QRectF(15, 25, 26, 22), 2, 2)
        p.drawLine(QPointF(28, 35), QPointF(28, 47))
    elif key == "chat":
        p.drawRoundedRect(QRectF(9, 12, 38, 26), 5, 5)
        p.drawPolyline(QPolygonF([QPointF(18, 38), QPointF(16, 47), QPointF(27, 38)]))
        p.drawLine(QPointF(18, 23), QPointF(38, 23))
        p.drawLine(QPointF(18, 29), QPointF(33, 29))
    elif key == "contacts":
        p.drawEllipse(QRectF(19, 9, 18, 18))
        p.drawArc(QRectF(12, 29, 32, 24), 20 * 16, 140 * 16)
    elif key == "send":
        p.drawPolygon(QPolygonF([QPointF(9, 25), QPointF(48, 10), QPointF(33, 47), QPointF(25, 32)]))
        p.drawLine(QPointF(25, 32), QPointF(48, 10))
    elif key == "add_friend":
        p.drawEllipse(QRectF(12, 10, 17, 17))
        p.drawArc(QRectF(7, 28, 27, 22), 20 * 16, 140 * 16)
        p.drawLine(QPointF(40, 14), QPointF(40, 30))
        p.drawLine(QPointF(32, 22), QPointF(48, 22))
    elif key == "zombie":
        p.drawEllipse(QRectF(10, 9, 36, 36))
        p.drawLine(QPointF(20, 20), QPointF(26, 26))
        p.drawLine(QPointF(26, 20), QPointF(20, 26))
        p.drawLine(QPointF(32, 20), QPointF(38, 26))
        p.drawLine(QPointF(38, 20), QPointF(32, 26))
        p.drawLine(QPointF(20, 36), QPointF(36, 36))
    elif key == "fission":
        for cx, cy in ((28, 10), (13, 38), (43, 38)):
            p.drawEllipse(QRectF(cx - 5, cy - 5, 10, 10))
        p.drawLine(QPointF(28, 15), QPointF(15, 33))
        p.drawLine(QPointF(28, 15), QPointF(41, 33))
        p.drawLine(QPointF(18, 38), QPointF(38, 38))
    elif key == "material":
        p.drawPolygon(QPolygonF([
            QPointF(8, 16), QPointF(23, 16), QPointF(28, 21), QPointF(48, 21),
            QPointF(44, 46), QPointF(12, 46),
        ]))
        p.drawLine(QPointF(8, 16), QPointF(8, 40))
    elif key == "settings":
        p.drawEllipse(QRectF(19, 19, 18, 18))
        p.drawEllipse(QRectF(25, 25, 6, 6))
        for x1, y1, x2, y2 in ((28, 6, 28, 14), (28, 42, 28, 50), (6, 28, 14, 28),
                               (42, 28, 50, 28), (12, 12, 18, 18), (38, 38, 44, 44),
                               (44, 12, 38, 18), (18, 38, 12, 44)):
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    else:
        p.drawEllipse(QRectF(14, 14, 28, 28))
    p.end()
    return QIcon(pix)


class TopNavButton(QToolButton):
    def __init__(self, text: str, icon_name: str, key: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self.setText(text)
        self.setIcon(_icon(icon_name))
        self.setIconSize(QSize(22, 22))
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setObjectName("TopNavButton")
        self.setFixedSize(92, 74)
        self.setCursor(Qt.PointingHandCursor)

    def set_active(self, active: bool) -> None:
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class SideRailButton(QToolButton):
    def __init__(self, text: str, icon_name: str, key: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self.setText(text)
        self.setToolTip(text)
        self.setAccessibleName(text)
        self.setIcon(_rail_icon(key))
        self.setIconSize(QSize(26, 26))
        # Original 9.9.9 rail: icon with a compact label underneath.
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setObjectName("SideRailButton")
        self.setFixedSize(88, 62)
        self.setCursor(Qt.PointingHandCursor)

    def set_active(self, active: bool) -> None:
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class CloudPlaceholderPage(QWidget):
    def __init__(self, back, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 26, 28, 26)
        root.setSpacing(14)
        header = Card("云端功能", "云端能力与本地真实微信数据相互独立")
        body = QVBoxLayout()
        body.setSpacing(10)
        body.addWidget(QLabel("当前复刻版仅接入本地功能与真实微信桥接。"))
        hint = QLabel("云端备份、云端同步和云端客服接口尚未接入；本地群聊、通讯录、群发、客服与素材库功能不受影响。")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        body.addWidget(hint)
        back_btn = QPushButton("返回功能大全")
        back_btn.setObjectName("OutlinePrimary")
        back_btn.clicked.connect(back)
        body.addWidget(back_btn, 0, Qt.AlignLeft)
        header.add_layout(body)
        root.addWidget(header)
        root.addStretch(1)


class MainWindow(QMainWindow):
    def __init__(self, context, manager):
        super().__init__()
        self.context = context
        self.manager = manager
        self.setWindowTitle("WeTool Pro 复刻版 - 微信社群管理工具")
        self.setMinimumSize(1180, 760)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
        width = min(1500, avail.width() - 30) if avail else 1440
        height = min(940, avail.height() - 40) if avail else 900
        self.resize(max(1180, width), max(760, height))

        central = QWidget()
        central.setObjectName("Root")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_topbar())

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        body_layout.addWidget(self._build_rail())
        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentStack")
        body_layout.addWidget(self.stack, 1)
        root.addWidget(body, 1)
        self.setCentralWidget(central)

        self._pages: dict[str, QWidget] = {}
        self._page_widgets: dict[str, QWidget] = {}
        self._current = "home"
        self._home = HomePage(context, manager, self.open_plugin, self.open_center)
        self._add_page("home", self._home)
        self.stack.setCurrentWidget(self._home)

        self.manager.plugin_state_changed.connect(lambda *_: self._refresh_runtime())
        context.service.event_received.connect(lambda *_: self._refresh_runtime())
        context.service.connection_changed.connect(lambda *_: self._refresh_runtime())
        self._refresh_runtime()
        self._sync_active()

    # ------------------------------------------------------------------ chrome
    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(92)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(4)

        brand = QWidget()
        brand.setObjectName("BrandBlock")
        brand.setFixedWidth(318)
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(9)
        logo = QLabel()
        logo.setFixedSize(40, 40)
        pix = _icon("brand_logo.png", 40).pixmap(40, 40)
        if not pix.isNull():
            logo.setPixmap(pix)
        else:
            logo.setText("W")
        bl.addWidget(logo)
        bv = QVBoxLayout()
        bv.setSpacing(0)
        title = QLabel("WeTool 企业版")
        title.setObjectName("BrandName")
        sub = QLabel("专业的微信辅助工具管理平台")
        sub.setObjectName("BrandSub")
        bv.addWidget(title)
        bv.addWidget(sub)
        bl.addLayout(bv)
        layout.addWidget(brand)

        # The original 9.9.9 shell uses the left icon rail for navigation.
        # Keep this dict for callers/tests that probe active top navigation.
        self.nav_buttons: dict[str, TopNavButton] = {}
        layout.addStretch(1)

        service_btn = QPushButton("联系客服")
        service_btn.setObjectName("TopServiceButton")
        service_btn.clicked.connect(self._contact_us)
        layout.addWidget(service_btn)
        layout.addSpacing(10)

        account = QFrame()
        account.setObjectName("AccountCard")
        account.setFixedSize(220, 54)
        al = QHBoxLayout(account)
        al.setContentsMargins(10, 5, 10, 5)
        al.setSpacing(8)
        avatar = QLabel("管")
        avatar.setFixedSize(28, 28)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet("background:#4C7DFF; color:white; border-radius:14px; font-size:12px; font-weight:700;")
        al.addWidget(avatar)
        av = QVBoxLayout()
        av.setSpacing(0)
        self.account_id = QLabel("ID：读取中")
        self.account_id.setObjectName("AccountId")
        self.account_role = QLabel("主账号 · 微信在线")
        self.account_role.setObjectName("AccountRole")
        av.addWidget(self.account_id)
        av.addWidget(self.account_role)
        al.addLayout(av, 1)
        layout.addWidget(account)
        return bar

    def _build_rail(self) -> QFrame:
        rail = QFrame()
        rail.setObjectName("SideRail")
        rail.setFixedWidth(96)
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(4, 8, 4, 8)
        layout.setSpacing(4)
        self.rail_buttons: dict[str, SideRailButton] = {}
        specs = [
            ("home", "功能大全", "side_local.png"),
            ("chat", "客服", "top_customer.png"),
            ("contacts", "通讯录", "side_sync.png"),
            ("send", "群发", "top_group_send.png"),
            ("add_friend", "加群好友", "top_add_friend.png"),
            ("zombie", "僵尸粉", "top_zombie.png"),
            ("fission", "社群裂变", "top_fission.png"),
            ("material", "素材库", "top_material.png"),
            ("settings", "基础设置", "side_settings.png"),
        ]
        for key, text, icon_name in specs:
            button = SideRailButton(text, icon_name, key)
            button.clicked.connect(lambda _=False, k=key: self.open_side(k))
            self.rail_buttons[key] = button
            layout.addWidget(button)
        layout.addStretch(1)
        hint = QLabel("本地\n真实微信")
        hint.setObjectName("RailHint")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)
        return rail

    # ------------------------------------------------------------------ pages
    def _add_page(self, key: str, widget: QWidget) -> None:
        self._pages[key] = widget
        self._page_widgets[key] = widget
        self.stack.addWidget(widget)

    def _wrap_scroll(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(widget)
        return scroll

    def _set_current(self, key: str) -> None:
        widget = self._pages.get(key)
        if not widget:
            return
        self.stack.setCurrentWidget(widget)
        self._current = key
        self._sync_active()

    def open_top(self, key: str) -> None:
        mapping = {
            "home": "home",
            "chat": "WPPageChatMsg",
            "send": "WPPageSendMsg",
            "add_friend": "WPPageAddFriend",
            "zombie": "WPPageZoombe",
            "fission": "WPPromotionTool",
            "material": "WPCloudML",
        }
        if key == "home":
            self._set_current("home")
            self._home.refresh()
            return
        self.open_plugin(mapping[key], top_key=key)

    def open_side(self, key: str) -> None:
        if key == "local":
            key = "home"
        if key == "home":
            self._set_current("home")
            self._home.refresh()
        elif key == "chat":
            self.open_plugin("WPPageChatMsg", top_key="chat")
        elif key == "contacts":
            self.open_plugin("WPContactManager", top_key="contacts")
        elif key == "send":
            self.open_plugin("WPPageSendMsg", top_key="send")
        elif key == "add_friend":
            self.open_plugin("WPPageAddFriend", top_key="add_friend")
        elif key == "zombie":
            self.open_plugin("WPPageZoombe", top_key="zombie")
        elif key == "fission":
            self.open_plugin("WPPromotionTool", top_key="fission")
        elif key == "material":
            self.open_plugin("WPCloudML", top_key="material")
        elif key == "settings":
            self.open_settings()

    def open_plugin(self, plugin_id: str, top_key: str = "") -> None:
        plugin = self.manager.get(plugin_id)
        if not plugin:
            return
        if plugin_id in self._pages:
            self._set_current(plugin_id)
            if top_key:
                self._set_top_active(top_key)
            return
        try:
            page = plugin.page()
            if page is None:
                return
            full_bleed = plugin_id in {"WPContactManager", "WPPageChatMsg", "WPCloudML"}
            if full_bleed:
                self._add_page(plugin_id, page)
            else:
                self._add_page(plugin_id, self._wrap_scroll(page))
            self._page_widgets[plugin_id] = page
            self._set_current(plugin_id)
            if top_key:
                self._set_top_active(top_key)
        except Exception as exc:  # keep shell alive
            import os
            import traceback
            traceback.print_exc()
            if os.environ.get("WETOOL_NO_DIALOG") != "1":
                QMessageBox.critical(self, "插件加载失败", f"{plugin.name}: {exc}")

    def open_center(self) -> None:
        # 功能大全 is now the plugin center; kept as a compatibility entry point.
        self._set_current("home")

    def open_settings(self) -> None:
        if "settings" not in self._pages:
            self._add_page("settings", self._wrap_scroll(SettingsPage(self.context)))
        self._set_current("settings")

    # ------------------------------------------------------------------ state
    def _set_top_active(self, key: str) -> None:
        for k, button in self.nav_buttons.items():
            button.set_active(k == key)

    def _sync_active(self) -> None:
        # Left icon rail is the single navigation control, matching the original shell.
        key = self._current
        side_key = {
            "home": "home",
            "WPPageChatMsg": "chat",
            "WPContactManager": "contacts",
            "WPPageSendMsg": "send",
            "WPPageAddFriend": "add_friend",
            "WPPageZoombe": "zombie",
            "WPPromotionTool": "fission",
            "WPCloudML": "material",
            "settings": "settings",
        }.get(key, "home")
        for k, button in self.rail_buttons.items():
            button.set_active(k == side_key)

    def _refresh_runtime(self) -> None:
        try:
            status = self.context.service.status()
        except Exception as exc:  # noqa: BLE001
            status = {"connected": False, "detail": str(exc)}
        connected = bool(status.get("connected"))
        nickname = status.get("nickname") or "未登录"
        wxid = status.get("wxid") or "—"
        self.account_id.setText(f"ID：{nickname}")
        self.account_role.setText(f"{wxid[:20]} · {'微信在线' if connected else '微信离线'}")
        self.account_role.setStyleSheet(
            f"color:{'#18A058' if connected else '#D97706'}; font-size:11px; background:transparent;"
        )
        if self._current == "home":
            self._home.refresh()

    def _contact_us(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("联系我们")
        dialog.setMinimumWidth(420)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)
        title = QLabel("WeTool Pro 复刻版")
        title.setStyleSheet("font-size:16px; font-weight:700;")
        layout.addWidget(title)
        body = QLabel(
            "本项目为本地可运行复刻版，微信群聊、通讯录和真实微信桥接均在本地完成。\n"
            "遇到界面或同步问题，请把问题页面和操作步骤记录下来，交给项目维护者排查。"
        )
        body.setWordWrap(True)
        body.setObjectName("Muted")
        layout.addWidget(body)
        button = QPushButton("知道了")
        button.setObjectName("Primary")
        button.clicked.connect(dialog.accept)
        layout.addWidget(button, 0, Qt.AlignRight)
        dialog.exec()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.manager.stop_all()
        self.context.service.stop()
        event.accept()
