from __future__ import annotations

from typing import Callable

from odoo_env.modules.deployments.application.ports.output.code import CodeSource
from odoo_env.modules.deployments.application.ports.output.images import Images
from odoo_env.modules.deployments.application.ports.output.production import Databases, State
from odoo_env.modules.deployments.application.ports.output.records import History, Progress
from odoo_env.modules.deployments.application.recovery import undo
from odoo_env.modules.deployments.domain.release import Production, new_production
from odoo_env.shared.failure import Failure


class Initialize:
    """Creates production, only the first time. It does not start it."""

    def __init__(self, code: CodeSource, images: Images, databases: Databases, state: State,
                 history: History, progress: Progress, new_id: Callable[[], str]) -> None:
        self._code = code
        self._images = images
        self._databases = databases
        self._state = state
        self._history = history
        self._progress = progress
        self._new_id = new_id

    def initialize(self, admin_password: str) -> Production:
        if self._state.current():
            raise Failure("ALREADY_INITIALIZED")
        self._progress.step("FETCH_CODE")
        code = self._code.fetch()
        self._progress.step("BUILD_IMAGE")
        moment = self._new_id()
        production = new_production(self._images.build(moment, code), moment)
        try:
            self._progress.step("CREATE_DATABASE")
            self._databases.create(production, admin_password)
            self._state.set(production)
        except BaseException as error:  # Also when it is interrupted
            undo(error, lambda: self._state.set(None),
                 lambda: self._databases.drop(production))
            raise
        self._history.add("init", production)
        return production
