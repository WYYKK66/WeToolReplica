"""白名单 plugin (WPWhiteUserManager)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import ListManagerPlugin


class WhiteUserManagerPlugin(ListManagerPlugin):
    default_config = {'enabled': True, 'running': False, 'settings': {}}

