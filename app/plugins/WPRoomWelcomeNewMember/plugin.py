"""欢迎新人 plugin (WPRoomWelcomeNewMember)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class RoomWelcomeNewMemberPlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'send_delay': 2, 'welcome_image': ''},
 'rules': [{'event': 'member_joined',
            'name': '新人欢迎',
            'action': '发送欢迎语',
            'match_mode': 'none',
            'keywords': [],
            'action_text': '[@新人] 欢迎加入{group}，请先看群公告，有问题随时交流。'}]}

