"""What the commands of both environments share: interruptions, and how they say what failed."""

from __future__ import annotations

import signal
import sys
from collections.abc import Mapping
from typing import Callable

from odoo_env.modules.repositories.infrastructure.texts import TEXTS as REPOSITORIES
from odoo_env.shared.failure import Failure

COMMON = {
    **REPOSITORIES,
    "COMMAND_FAILED": "This failed: {command}",
    "INVALID_SETTING": "{name} is missing or not valid.",
    "TOOL_MISSING": "{tool} is not installed.",
}
INTERRUPTIONS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def interrupt(*_: object) -> None:
    """Only once: what puts production back must not be interrupted too."""
    for number in INTERRUPTIONS:
        signal.signal(number, signal.SIG_IGN)
    raise KeyboardInterrupt


def execute(command: Callable[[], None], texts: Mapping[str, str], interrupted: str) -> None:
    for number in INTERRUPTIONS:
        signal.signal(number, interrupt)
    try:
        command()
    except Failure as failure:
        log = failure.details.get("log")
        text = {**COMMON, **texts}[failure.reason].format(**failure.details)
        sys.exit((f"{log}\n" if log else "") + f"ERROR: {text}")
    except KeyboardInterrupt:
        sys.exit(f"ERROR: Interrupted. {interrupted}")
