from __future__ import annotations

from odoo_env.modules.repositories.application.ports.input.fetch_repositories import (
    FetchRepositories,
    Source,
)
from odoo_env.modules.repositories.application.ports.output.development import (
    DevelopmentFiles,
    DevelopmentOdoo,
)


class InitializeDevelopment:
    """Brings the code and builds the image. The database is only created if it is missing."""

    def __init__(self, repositories: FetchRepositories, files: DevelopmentFiles,
                 odoo: DevelopmentOdoo) -> None:
        self._repositories = repositories
        self._files = files
        self._odoo = odoo

    def fetch(self) -> list[Source]:
        sources = self._repositories.fetch()
        self._files.write(sources)
        return sources

    def build(self) -> None:
        self._odoo.build()

    def create_database(self) -> bool:
        if self._odoo.has_database():
            return False
        self._odoo.create_database()
        return True
