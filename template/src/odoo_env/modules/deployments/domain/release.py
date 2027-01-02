from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from odoo_env.shared.failure import Failure


@dataclass(frozen=True)
class Release:
    """The exact code that runs, with what is needed to build it again."""

    id: str
    odoo_image: str
    commits: Mapping[str, str]
    libraries: tuple[str, ...]

    def __post_init__(self) -> None:
        # It may come from a backup, and it ends in commands
        valid = (re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{6}", self.id)
                 and re.fullmatch(r"odoo@sha256:[0-9a-f]{64}", self.odoo_image)
                 and all(re.fullmatch(r"[0-9a-f]{40,64}", commit)
                         for commit in self.commits.values())
                 # An exact version or an address, and never an option of pip
                 and all(re.fullmatch(r"\w[\w.-]*(={2,3}[\w.!+-]+| @ \S+)", library)
                         for library in self.libraries))
        if not valid:
            raise Failure("INVALID_RELEASE", release=self.id)


@dataclass(frozen=True)
class Production:
    """What the client uses: a release and its database."""

    release: Release
    database: str


def new_production(release: Release, moment: str) -> Production:
    """Always in a new database, so that nothing overwrites the one in use."""
    return Production(release, "odoo_" + moment.replace("-", "_"))
