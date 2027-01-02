from __future__ import annotations

from typing import Protocol

from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.deployments.domain.release import Release


class Images(Protocol):
    def build(self, release_id: str, code: Code) -> Release: ...

    def exists(self, release: Release) -> bool: ...

    def rebuild(self, release: Release, code: Code) -> None:
        """The same Odoo and libraries that the release had."""
