from __future__ import annotations

import os
from pathlib import Path

from odoo_env.modules.repositories.application.ports.input.fetch_repositories import Source

HEADER = "# Written by make: do not edit.\n"


class ComposeFiles:
    """What Docker Compose needs for development: the modules and the configuration."""

    def __init__(self, root: Path, options: tuple[str, ...]) -> None:
        self._root = root
        self._options = "\n      ".join(options)

    def write(self, sources: list[Source]) -> None:
        # Odoo does not start with a folder that has no modules. The first one is of the
        # image, empty: without repositories it needs one all the same
        used = [source.folder for source in sources if source.has_modules]
        addons = ["/mnt/extra-addons", *(f"/mnt/repos/{folder.name}" for folder in used)]
        volumes = "".join(
            f'      - "./{os.path.relpath(folder, self._root)}:/mnt/repos/{folder.name}:ro"\n'
            for folder in used)
        if volumes:
            volumes = "    volumes:\n" + volumes
        requirements = "\n".join(source.requirements for source in sources)
        (self._root / "requirements.txt").write_text(HEADER + requirements, encoding="utf-8")
        (self._root / "compose.override.yaml").write_text(
            f"""{HEADER}services:
  odoo:
    configs:
      - source: odoo
        target: /etc/odoo/odoo.conf
{volumes}
configs:
  odoo:
    content: |
      [options]
      addons_path = {",".join(addons)}
      data_dir = /var/lib/odoo
      db_name = odoo
      {self._options}
""", encoding="utf-8")
