from __future__ import annotations

from odoo_env.modules.deployments.application.image import prepare_image
from odoo_env.modules.deployments.application.ports.output.code import CodeSource
from odoo_env.modules.deployments.application.ports.output.images import Images
from odoo_env.modules.deployments.application.ports.output.production import Site, State
from odoo_env.modules.deployments.application.ports.output.records import Progress
from odoo_env.shared.failure import Failure


class Start:
    """Starts the production that there is, with its own image and database."""

    def __init__(self, code: CodeSource, images: Images, site: Site, state: State,
                 progress: Progress) -> None:
        self._code = code
        self._images = images
        self._site = site
        self._state = state
        self._progress = progress

    def start(self) -> None:
        current = self._state.current()
        if not current:
            raise Failure("NOT_INITIALIZED")
        prepare_image(current.release, self._images, self._code, self._progress)
        self._progress.step("START")
        self._site.start(current)
