"""素材库 plugin (WPCloudML)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import MaterialPlugin


class CloudMLPlugin(MaterialPlugin):
    default_config = {'enabled': True, 'running': False, 'settings': {}}

