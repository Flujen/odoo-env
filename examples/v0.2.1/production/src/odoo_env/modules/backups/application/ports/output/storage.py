from __future__ import annotations

from pathlib import Path
from typing import Protocol

from odoo_env.modules.backups.domain.backup import Backup


class Storage(Protocol):
    def begin(self, backup: Backup) -> Path:
        """The file to write the data in. It is not a backup until it is finished."""

    def finish(self, backup: Backup) -> None:
        """Checks the data and keeps it."""

    def discard(self, backup: Backup) -> None: ...

    def ids(self) -> list[str]: ...

    def find(self, backup_id: str) -> Backup: ...

    def data(self, backup: Backup) -> Path:
        """The file with the data, after checking it."""
