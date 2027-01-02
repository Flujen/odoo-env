from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from odoo_env.shared.failure import Failure


@dataclass(frozen=True)
class Backup:
    """The data of a moment, and the release that was running: one without the other may not
    open."""

    id: str
    release: Mapping[str, Any]

    def __post_init__(self) -> None:
        # It is also the name of a folder
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{6}", self.id):
            raise Failure("BACKUP_NOT_FOUND", backup=self.id)
