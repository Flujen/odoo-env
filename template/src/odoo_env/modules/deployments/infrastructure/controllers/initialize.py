from __future__ import annotations

from typing import Callable

from odoo_env.modules.deployments.application.interactors.initialize import Initialize


class InitializeController:
    def __init__(self, interactor: Initialize, new_password: Callable[[], str]) -> None:
        self._interactor = interactor
        self._new_password = new_password

    def run(self) -> None:
        password = self._new_password()
        self._interactor.initialize(password)
        print("Production is created. Start it with make up\n"
              f"User: admin\nPassword: {password}\n"
              "The password is not saved nor shown again: keep it now.")
