from __future__ import annotations

from collections.abc import Mapping

from odoo_env.modules.repositories.application.ports.input.fetch_repositories import Source
from odoo_env.modules.repositories.application.ports.output.checkouts import (
    Checkouts,
    RepositoryList,
)
from odoo_env.modules.repositories.domain.repository import Repository, parse_list
from odoo_env.shared.failure import Failure


class FetchRepositoriesInteractor:
    def __init__(self, repository_list: RepositoryList, checkouts: Checkouts) -> None:
        self._list = repository_list
        self._checkouts = checkouts

    def fetch(self, commits: Mapping[str, str] | None = None) -> list[Source]:
        if commits is None:
            queue = parse_list(self._list.read())
        else:
            queue = [Repository.parse(name) for name in commits]
        sources: dict[Repository, Source] = {}
        for repository in queue:
            if repository in sources:
                continue
            for other in sources:
                if other.name == repository.name:
                    raise Failure("SAME_FOLDER", one=str(other), other=str(repository))
            commit = commits[str(repository)] if commits is not None else None
            checkout = self._checkouts.get(repository, commit)
            sources[repository] = Source(str(repository), checkout.folder, checkout.commit,
                                         checkout.requirements, checkout.has_modules)
            if commits is None:
                queue += parse_list(checkout.repos)
        return list(sources.values())
