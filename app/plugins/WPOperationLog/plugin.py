"""操作日志 plugin (WPOperationLog)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import StatisticsPlugin


class OperationLogPlugin(StatisticsPlugin):
    default_config = {'enabled': True, 'running': False, 'settings': {'record_types': '加好友,邀请入群'}}

