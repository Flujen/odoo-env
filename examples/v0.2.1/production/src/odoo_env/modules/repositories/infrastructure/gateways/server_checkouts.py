from __future__ import annotations

from pathlib import Path

from odoo_env.modules.repositories.application.ports.output.checkouts import Checkout
from odoo_env.modules.repositories.domain.repository import Repository
from odoo_env.modules.repositories.infrastructure.gateways.folder import read_checkout
from odoo_env.shared.runner import Runner


class ServerCheckouts:
    """Always its own clone, in an exact commit: never a folder that someone left there."""

    def __init__(self, git: Runner, clones: Path, url: str, branch: str) -> None:
        self._git = git
        self._clones = clones
        self._url = url
        self._branch = branch

    def get(self, repository: Repository, commit: str | None) -> Checkout:
        clone = self._clones / repository.name
        url = f"{self._url}/{repository}.git"
        if (clone / ".git").is_dir():
            # Another owner may have the same name
            self._git("-C", str(clone), "remote", "set-url", "origin", url)
            self._git("-C", str(clone), "fetch", "--quiet", "--prune", "origin")
        else:
            self._git("clone", "--quiet", "--no-checkout", url, str(clone))
        self._git("-C", str(clone), "checkout", "--quiet", "--force", "--detach",
                  commit or f"origin/{self._branch}")
        self._git("-C", str(clone), "clean", "--quiet", "-ffdx")
        return read_checkout(clone, self._git("-C", str(clone), "rev-parse", "HEAD").strip())
