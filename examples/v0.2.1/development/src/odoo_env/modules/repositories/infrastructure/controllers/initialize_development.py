from __future__ import annotations

import os
from pathlib import Path

from odoo_env.modules.repositories.application.interactors.initialize_development import (
    InitializeDevelopment,
)


class InitializeDevelopmentController:
    def __init__(self, interactor: InitializeDevelopment, root: Path) -> None:
        self._interactor = interactor
        self._root = root

    def run(self) -> None:
        for source in self._interactor.fetch():
            print(f"{source.repository}: {os.path.relpath(source.folder, self._root)}")
            if not source.has_modules:
                print("  It has no modules yet: left out.")
        print("Building the image (the first time takes some minutes)...", flush=True)
        self._interactor.build()
        print("Preparing the database...", flush=True)
        if self._interactor.create_database():
            print("It was created. User: admin. Password: admin")
        else:
            print("It already exists: it was not touched.")
        print("Ready. Start it with make up")
