from __future__ import annotations

from odoo_env.modules.deployments.application.ports.output.production import Site, State
from odoo_env.modules.deployments.application.ports.output.records import Progress
from odoo_env.shared.failure import Failure


class Start:
    """Starts the production that there is, with its own image and database."""

    def __init__(self, site: Site, state: State, progress: Progress) -> None:
        self._site = site
        self._state = state
        self._progress = progress

    def start(self) -> None:
        current = self._state.current()
        if not current:
            raise Failure("NOT_INITIALIZED")
        self._progress.step("START")
        self._site.start(current)
