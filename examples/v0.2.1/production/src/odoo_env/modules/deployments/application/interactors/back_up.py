from __future__ import annotations

from odoo_env.modules.deployments.application.ports.output.backups import Backups
from odoo_env.modules.deployments.application.ports.output.production import State
from odoo_env.modules.deployments.application.ports.output.records import Progress
from odoo_env.shared.failure import Failure


class BackUp:
    """Saves what runs in production, without stopping it."""

    def __init__(self, backups: Backups, state: State, progress: Progress) -> None:
        self._backups = backups
        self._state = state
        self._progress = progress

    def back_up(self) -> str:
        current = self._state.current()
        if not current:
            raise Failure("NOT_INITIALIZED")
        self._progress.step("BACK_UP")
        return self._backups.create(current)
