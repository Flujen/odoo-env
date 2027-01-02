from __future__ import annotations

from odoo_env.modules.deployments.domain.release import Production
from odoo_env.modules.deployments.infrastructure.gateways.release_data import image_name
from odoo_env.shared.runner import Runner

SET_PASSWORD = """
import os
env.ref("base.user_admin").password = os.environ["ADMIN_PASSWORD"]
env.cr.commit()
"""


class OdooDatabases:
    def __init__(self, odoo: Runner, compose: Runner, name: str) -> None:
        self._odoo = odoo
        self._compose = compose
        self._name = name

    def create(self, production: Production, admin_password: str) -> None:
        image = image_name(self._name, production.release)
        self._odoo("--database", production.database, "--init", "base",
                   "--stop-after-init", image=image)
        # A database is born with the password "admin"
        self._odoo("shell", "--database", production.database, "--no-http", image=image,
                   text=SET_PASSWORD, env={"ADMIN_PASSWORD": admin_password})

    def drop(self, production: Production) -> None:
        name = production.database
        if self._sql(f"SELECT 1 FROM pg_database WHERE datname = '{name}'", "postgres"):
            self._odoo("db", "drop", name, image=image_name(self._name, production.release))

    def _sql(self, query: str, database: str) -> str:
        return self._compose("exec", "-T", "db", "psql", "--username", "odoo", "--dbname",
                             database, "--no-align", "--tuples-only", "--command",
                             query).strip()
