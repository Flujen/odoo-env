from __future__ import annotations

import re
from dataclasses import dataclass

from odoo_env.shared.failure import Failure


@dataclass(frozen=True)
class Repository:
    owner: str
    name: str

    @classmethod
    def parse(cls, text: str) -> Repository:
        owner, _, name = text.partition("/")
        # The name is also a folder: "." and ".." would be another one
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", text) or name in (".", ".."):
            raise Failure("INVALID_REPOSITORY", repository=text)
        return cls(owner, name)

    def __str__(self) -> str:
        return f"{self.owner}/{self.name}"


def parse_list(text: str) -> list[Repository]:
    """The repositories of a repos.txt: one in each line, with comments."""
    words = [line.split()[0] for line in text.splitlines() if line.strip()]
    return [Repository.parse(word) for word in words if not word.startswith("#")]
