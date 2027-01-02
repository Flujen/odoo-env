from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from odoo_env.modules.deployments.application.ports.output.backups import Backups
from odoo_env.modules.deployments.application.ports.output.code import CodeSource
from odoo_env.modules.deployments.application.ports.output.images import Images
from odoo_env.modules.deployments.application.ports.output.production import (
    Databases,
    Site,
    State,
)
from odoo_env.modules.deployments.application.ports.output.records import History, Progress
from odoo_env.modules.deployments.application.recovery import undo
from odoo_env.modules.deployments.domain.release import Production, new_production
from odoo_env.shared.failure import Failure


@dataclass(frozen=True)
class Restored:
    production: Production
    saved_as: str
    """The backup of what was replaced, or nothing."""
    kept_database: str
    """What was replaced, when it is still in the server."""


class Restore:
    """Goes back to the data and the code of a backup.

    Production is not touched until the backup is loaded in another database, and comes back
    as it was if anything fails.
    """

    def __init__(self, backups: Backups, code: CodeSource, images: Images,
                 databases: Databases, site: Site, state: State, history: History,
                 progress: Progress, new_id: Callable[[], str]) -> None:
        self._backups = backups
        self._code = code
        self._images = images
        self._databases = databases
        self._site = site
        self._state = state
        self._history = history
        self._progress = progress
        self._new_id = new_id

    def replaces_production(self) -> bool:
        return self._state.current() is not None

    def restore(self, backup_id: str, save_current: bool = True) -> Restored:
        self._progress.step("CHECK_BACKUP")
        release = self._backups.release(backup_id)
        current = self._state.current()
        if not self._images.exists(release):
            self._progress.step("FETCH_CODE")
            code = self._code.fetch(release.commits)
            self._progress.step("BUILD_IMAGE")
            self._images.rebuild(release, code)
        new = new_production(release, self._new_id())
        saved_as = ""
        try:
            self._progress.step("LOAD_BACKUP")
            self._backups.load(backup_id, new)
            if current:
                # From here nobody writes data that would be lost
                self._site.stop()
                if save_current:
                    self._progress.step("BACK_UP")
                    saved_as = self._save(current)
            self._progress.step("START")
            self._state.set(new)
            self._site.start(new)
        except BaseException as error:  # Also when it is interrupted
            self._go_back(error, current, new)
            raise
        self._history.add("restore", new, backup_id)
        return Restored(new, saved_as, self._drop_replaced(current, saved_as))

    def _save(self, current: Production) -> str:
        try:
            return self._backups.create(current)
        except Failure as failure:
            raise Failure("CURRENT_NOT_SAVED", log=failure.details.get("log", "")) from failure

    def _go_back(self, error: BaseException, current: Production | None,
                 new: Production) -> None:
        start = (lambda: self._site.start(current)) if current else self._site.stop
        undo(error, lambda: self._state.set(current), start,
             lambda: self._databases.drop(new))

    def _drop_replaced(self, current: Production | None, saved_as: str) -> str:
        if not current:
            return ""
        if saved_as:
            try:
                self._databases.drop(current)
                return ""
            except Failure:
                pass  # The restore is done: what is left over only uses space
        return current.database
