"""群名守护 plugin (WPRoomProtectName)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class RoomProtectNamePlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'check_interval': 5},
 'rules': [{'event': 'room_name_changed',
            'name': '恢复群名',
            'action': '修改群名',
            'match_mode': 'none',
            'keywords': [],
            'action_text': ''}]}

