from __future__ import annotations

from odoo_env.modules.deployments.application.interactors.start import Start


class StartController:
    def __init__(self, interactor: Start, url: str) -> None:
        self._interactor = interactor
        self._url = url

    def run(self) -> None:
        self._interactor.start()
        print(f"Production is open at {self._url}")
