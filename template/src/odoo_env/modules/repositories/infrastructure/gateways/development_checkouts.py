from __future__ import annotations

from pathlib import Path

from odoo_env.modules.repositories.application.ports.output.checkouts import Checkout
from odoo_env.modules.repositories.domain.repository import Repository
from odoo_env.modules.repositories.infrastructure.gateways.folder import read_checkout
from odoo_env.shared.runner import Runner


class DevelopmentCheckouts:
    """The clone next to the environment, in the branch it has, or one of its own."""

    def __init__(self, git: Runner, siblings: Path, clones: Path, url: str, branch: str) -> None:
        self._git = git
        self._siblings = siblings
        self._clones = clones
        self._url = url
        self._branch = branch

    def get(self, repository: Repository, commit: str | None) -> Checkout:
        sibling = self._siblings / repository.name
        if sibling.is_dir():
            return read_checkout(sibling)
        clone = self._clones / repository.name
        if clone.is_dir():
            self._git("-C", str(clone), "pull", "--quiet", "--ff-only")
        else:
            self._git("clone", "--quiet", "--branch", self._branch,
                      f"{self._url}/{repository}.git", str(clone))
        return read_checkout(clone)
