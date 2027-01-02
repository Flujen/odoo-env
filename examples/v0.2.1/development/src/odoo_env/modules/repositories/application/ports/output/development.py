from __future__ import annotations

from typing import Protocol

from odoo_env.modules.repositories.application.ports.input.fetch_repositories import Source


class DevelopmentFiles(Protocol):
    def write(self, sources: list[Source]) -> None: ...


class DevelopmentOdoo(Protocol):
    def build(self) -> None: ...

    def has_database(self) -> bool: ...

    def create_database(self) -> None: ...
