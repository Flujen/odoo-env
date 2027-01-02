from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from odoo_env.modules.backups.application.ports.output.storage import Storage


class ReadBackupsInteractor:
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def ids(self) -> list[str]:
        return self._storage.ids()

    def release(self, backup_id: str) -> Mapping[str, Any]:
        backup = self._storage.find(backup_id)
        self._storage.data(backup)
        return backup.release
