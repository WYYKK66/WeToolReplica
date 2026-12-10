"""群发 plugin (WPPageSendMsg)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import TaskAutomationPlugin


class PageSendMsgPlugin(TaskAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'send_interval': 5, 'max_per_day': 500, 'expire_hours': 24}}

