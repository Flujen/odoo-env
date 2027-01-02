from __future__ import annotations

from odoo_env.shared.failure import Failure
from odoo_env.shared.runner import Runner


class ComposeOdoo:
    def __init__(self, compose: Runner) -> None:
        self._compose = compose

    def build(self) -> None:
        self._compose("build")

    def has_database(self) -> bool:
        """One that was left half created does not count."""
        self._compose("up", "--detach", "--wait", "db")
        try:
            return bool(self._compose(
                "exec", "-T", "db", "psql", "--username", "odoo", "--dbname", "odoo",
                "--no-align", "--tuples-only", "--command",
                "SELECT 1 FROM ir_module_module WHERE name = 'base' "
                "AND state IN ('installed', 'to upgrade')").strip())
        except Failure:
            return False

    def create_database(self) -> None:
        self._compose("run", "--rm", "--no-TTY", "odoo", "odoo", "--init", "base",
                      "--stop-after-init")
