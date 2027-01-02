from __future__ import annotations

from pathlib import Path

from odoo_env.modules.backups.application.ports.input.backups import Site
from odoo_env.shared.runner import Runner


class OdooCopier:
    """The own commands of Odoo, that copy the database and the attached files together."""

    def __init__(self, odoo: Runner) -> None:
        self._odoo = odoo

    def dump(self, site: Site, file: Path) -> None:
        with open(file, "wb") as output:
            self._odoo("db", "dump", site.database, image=site.image, stdout=output)

    def load(self, site: Site, file: Path) -> None:
        # By the input: the user of the container may not be allowed to read the file.
        # --move keeps the identity of the database, because it is the same Odoo
        with open(file, "rb") as data:
            self._odoo("-c", 'cat > /tmp/data.zip && odoo db load --move "$0" /tmp/data.zip',
                       site.database, image=site.image, entrypoint="sh", stdin=data)
