from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from odoo_env.modules.repositories.domain.repository import Repository


@dataclass(frozen=True)
class Checkout:
    folder: Path
    commit: str
    repos: str
    requirements: str
    has_modules: bool


class Checkouts(Protocol):
    def get(self, repository: Repository, commit: str | None) -> Checkout: ...


class RepositoryList(Protocol):
    def read(self) -> str:
        """The repos.txt of the environment."""
