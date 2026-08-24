"""Cortex XDR Connector entrypoint."""
from __future__ import annotations

import handlers_connection  # noqa: F401
import handlers_incidents  # noqa: F401
import handlers_endpoints  # noqa: F401
import handlers_iocs  # noqa: F401
import handlers_scripts  # noqa: F401
import handlers_audit  # noqa: F401
import panels  # noqa: F401
import panels_center  # noqa: F401
import panels_settings  # noqa: F401
from app import ext, chat  # noqa: F401

extension = ext
