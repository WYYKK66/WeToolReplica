"""Page factory: maps a plugin's ui_type to a concrete page widget."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget

from app.ui.pages.base import PageBase
from app.ui.pages.bot_page import BotPage
from app.ui.pages.chat_page import ChatPage
from app.ui.pages.contacts_page import ContactsPage
from app.ui.pages.list_page import ListPage
from app.ui.pages.material_page import MaterialPage
from app.ui.pages.rule_page import RulePage
from app.ui.pages.simple_page import SimplePage
from app.ui.pages.stats_page import StatsPage
from app.ui.pages.task_page import TaskPage

PAGES = {
    "rule": RulePage,
    "task": TaskPage,
    "list": ListPage,
    "stats": StatsPage,
    "contacts": ContactsPage,
    "material": MaterialPage,
    "chat": ChatPage,
    "bot": BotPage,
    "simple": SimplePage,
}


def create_page(plugin, parent: QWidget | None = None) -> PageBase:
    cls = PAGES.get(getattr(plugin, "ui_type", "simple"), SimplePage)
    return cls(plugin, parent)
