from __future__ import annotations

from odoo_env.modules.backups.application.ports.input.backups import Site
from odoo_env.modules.backups.application.ports.output.database_copier import DatabaseCopier
from odoo_env.modules.backups.application.ports.output.storage import Storage


class LoadBackupInteractor:
    def __init__(self, storage: Storage, copier: DatabaseCopier) -> None:
        self._storage = storage
        self._copier = copier

    def load(self, backup_id: str, site: Site) -> None:
        self._copier.load(site, self._storage.data(self._storage.find(backup_id)))
