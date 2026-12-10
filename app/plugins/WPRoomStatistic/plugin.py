"""数据统计 plugin (WPRoomStatistic)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import StatisticsPlugin


class RoomStatisticPlugin(StatisticsPlugin):
    default_config = {'enabled': True, 'running': False, 'settings': {'export_dir': 'data/exports'}}

