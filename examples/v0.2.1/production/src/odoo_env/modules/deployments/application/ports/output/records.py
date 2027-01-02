from __future__ import annotations

from typing import Protocol

from odoo_env.modules.deployments.domain.release import Production


class History(Protocol):
    def add(self, action: str, production: Production, backup_id: str = "") -> None: ...


class Progress(Protocol):
    def step(self, code: str) -> None: ...
