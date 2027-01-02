from __future__ import annotations

from typing import Protocol

from odoo_env.modules.deployments.domain.release import Production, Release


class Backups(Protocol):
    def create(self, production: Production) -> str: ...

    def release(self, backup_id: str) -> Release: ...

    def load(self, backup_id: str, production: Production) -> None: ...
