from __future__ import annotations

from odoo_env.modules.deployments.application.interactors.back_up import BackUp


class BackUpController:
    def __init__(self, interactor: BackUp) -> None:
        self._interactor = interactor

    def run(self) -> None:
        print(f"Saved and checked: {self._interactor.back_up()}")
