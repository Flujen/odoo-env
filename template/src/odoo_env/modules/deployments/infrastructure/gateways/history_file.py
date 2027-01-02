from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from odoo_env.modules.deployments.domain.release import Production


class HistoryFile:
    def __init__(self, path: Path, user: str) -> None:
        self._path = path
        self._user = user

    def add(self, action: str, production: Production, backup_id: str = "") -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        words = [now, self._user, action, *([f"backup={backup_id}"] if backup_id else []),
                 f"release={production.release.id}",
                 *(f"{name}@{commit}" for name, commit in production.release.commits.items())]
        with open(self._path, "a", encoding="utf-8") as file:
            file.write(" ".join(words) + "\n")
