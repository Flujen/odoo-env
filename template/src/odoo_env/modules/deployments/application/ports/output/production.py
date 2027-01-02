from __future__ import annotations

from typing import Protocol

from odoo_env.modules.deployments.domain.release import Production


class Databases(Protocol):
    def create(self, production: Production, admin_password: str) -> None: ...

    def drop(self, production: Production) -> None:
        """Does nothing when it does not exist."""


class Site(Protocol):
    """The Odoo that the client opens."""

    def start(self, production: Production) -> None:
        """Returns when it opens, and fails if it does not."""

    def stop(self) -> None: ...

    def is_running(self) -> bool: ...


class State(Protocol):
    """Which production is in use."""

    def current(self) -> Production | None: ...

    def set(self, production: Production | None) -> None: ...
