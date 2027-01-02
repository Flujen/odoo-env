from __future__ import annotations

from pathlib import Path
from typing import Protocol

from odoo_env.modules.backups.application.ports.input.backups import Site


class DatabaseCopier(Protocol):
    def dump(self, site: Site, file: Path) -> None: ...

    def load(self, site: Site, file: Path) -> None: ...
