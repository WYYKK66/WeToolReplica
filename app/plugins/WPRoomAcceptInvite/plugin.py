"""接受群邀请 plugin (WPRoomAcceptInvite)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class RoomAcceptInvitePlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'invite_pattern': '.*'},
 'rules': [{'event': 'group_invite',
            'name': '自动接受邀请',
            'action': '接受邀请',
            'match_mode': 'none',
            'keywords': [],
            'action_text': ''}]}

