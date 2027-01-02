from __future__ import annotations

from collections.abc import Mapping

from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.repositories.application.ports.input.fetch_repositories import (
    FetchRepositories,
)


class RepositoriesCode:
    def __init__(self, repositories: FetchRepositories) -> None:
        self._repositories = repositories

    def fetch(self, commits: Mapping[str, str] | None = None) -> Code:
        sources = self._repositories.fetch(commits)
        return Code(
            commits={source.repository: source.commit for source in sources},
            addons=tuple(source.folder.name for source in sources if source.has_modules),
            requirements="\n".join(source.requirements for source in sources),
        )
