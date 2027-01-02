from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class Site:
    """A database, and the image that can read it."""

    image: str
    database: str


class CreateBackup(Protocol):
    def create(self, site: Site, release: Mapping[str, Any]) -> str:
        """Returns the id of the new backup, already checked."""


class ReadBackups(Protocol):
    def ids(self) -> list[str]: ...

    def release(self, backup_id: str) -> Mapping[str, Any]:
        """The release of a backup, after checking that its data can be read."""


class LoadBackup(Protocol):
    def load(self, backup_id: str, site: Site) -> None:
        """Writes the data in a database that does not exist yet."""
