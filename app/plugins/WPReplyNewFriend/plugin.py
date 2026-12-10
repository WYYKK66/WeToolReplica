"""新好友应答 plugin (WPReplyNewFriend)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class ReplyNewFriendPlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'max_keywords': 10, 'delay_seconds': 3},
 'rules': [{'event': 'friend_added',
            'name': '新好友欢迎',
            'action': '发送欢迎语',
            'match_mode': 'none',
            'keywords': [],
            'action_text': '您好，我是黑猫设计顾问，很高兴认识您。请问您家准备装修的面积和风格偏好？'}]}

