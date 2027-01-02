from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Source:
    """The code of a repository, ready to use."""

    repository: str
    folder: Path
    commit: str
    requirements: str
    has_modules: bool


class FetchRepositories(Protocol):
    def fetch(self, commits: Mapping[str, str] | None = None) -> list[Source]:
        """What repos.txt asks for or, with commits, exactly those."""
