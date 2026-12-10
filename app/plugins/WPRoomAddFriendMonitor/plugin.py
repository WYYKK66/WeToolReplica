"""踢私加好友 plugin (WPRoomAddFriendMonitor)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class RoomAddFriendMonitorPlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'monitor_keyword': '加我,私聊,微信', 'protect_admin': True},
 'rules': [{'event': 'group_message',
            'name': '私加好友处理',
            'action': '警告并移出',
            'match_mode': 'contains',
            'keywords': ['加我', '私聊'],
            'msg_types': ['card', 'text'],
            'action_text': '请勿在群内私加好友，如需对接请联系群主。'}]}

