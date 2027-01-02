from __future__ import annotations

from odoo_env.modules.backups.application.ports.input.backups import (
    CreateBackup,
    LoadBackup,
    ReadBackups,
    Site,
)
from odoo_env.modules.deployments.domain.release import Production, Release
from odoo_env.modules.deployments.infrastructure.gateways.release_data import (
    from_data,
    image_name,
    to_data,
)


class BackupsGateway:
    def __init__(self, name: str, create: CreateBackup, read: ReadBackups,
                 load: LoadBackup) -> None:
        self._name = name
        self._create = create
        self._read = read
        self._load = load

    def create(self, production: Production) -> str:
        return self._create.create(self._site(production), to_data(production.release))

    def release(self, backup_id: str) -> Release:
        return from_data(self._read.release(backup_id))

    def load(self, backup_id: str, production: Production) -> None:
        self._load.load(backup_id, self._site(production))

    def _site(self, production: Production) -> Site:
        return Site(image_name(self._name, production.release), production.database)
