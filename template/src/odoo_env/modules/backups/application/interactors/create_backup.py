from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Callable

from odoo_env.modules.backups.application.ports.input.backups import Site
from odoo_env.modules.backups.application.ports.output.database_copier import DatabaseCopier
from odoo_env.modules.backups.application.ports.output.storage import Storage
from odoo_env.modules.backups.domain.backup import Backup


class CreateBackupInteractor:
    def __init__(self, storage: Storage, copier: DatabaseCopier,
                 new_id: Callable[[], str]) -> None:
        self._storage = storage
        self._copier = copier
        self._new_id = new_id

    def create(self, site: Site, release: Mapping[str, Any]) -> str:
        backup = Backup(self._new_id(), release)
        file = self._storage.begin(backup)
        try:
            self._copier.dump(site, file)
            self._storage.finish(backup)
        except BaseException:  # Also when it is interrupted
            self._storage.discard(backup)
            raise
        return backup.id
