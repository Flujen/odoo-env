from __future__ import annotations

import json
import os
from pathlib import Path

from odoo_env.modules.deployments.domain.release import Production
from odoo_env.modules.deployments.infrastructure.gateways.release_data import (
    from_data,
    to_data,
)
from odoo_env.shared.failure import Failure


class StateFile:
    def __init__(self, path: Path) -> None:
        self._path = path

    def current(self) -> Production | None:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return Production(from_data(data["release"]), data["database"])
        except FileNotFoundError:
            return None
        except (ValueError, KeyError, TypeError):
            raise Failure("INVALID_STATE", file=self._path.name) from None

    def set(self, production: Production | None) -> None:
        if production is None:
            self._path.unlink(missing_ok=True)
            return
        if production == self.current():
            return  # Going back must not need space in a full disk
        # In one step: a power cut leaves the old one or the new one, never half
        new = self._path.with_suffix(".new")
        with open(new, "w", encoding="utf-8") as file:
            json.dump({"database": production.database,
                       "release": to_data(production.release)}, file, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(new, self._path)
