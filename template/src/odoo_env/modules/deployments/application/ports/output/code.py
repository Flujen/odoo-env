from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Code:
    commits: Mapping[str, str]
    addons: tuple[str, ...]
    requirements: str


class CodeSource(Protocol):
    def fetch(self, commits: Mapping[str, str] | None = None) -> Code:
        """The latest of each repository or, with commits, exactly those."""
