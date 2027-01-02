"""The command of development that prepares it. The others are only Docker, in the Makefile."""

from __future__ import annotations

from pathlib import Path

from odoo_env.main.command_line import execute
from odoo_env.main.config import git_environment, odoo_options, read_config
from odoo_env.modules.repositories.application.interactors.fetch_repositories import (
    FetchRepositoriesInteractor,
)
from odoo_env.modules.repositories.application.interactors.initialize_development import (
    InitializeDevelopment,
)
from odoo_env.modules.repositories.infrastructure.controllers.initialize_development import (
    InitializeDevelopmentController,
)
from odoo_env.modules.repositories.infrastructure.gateways.development_checkouts import (
    DevelopmentCheckouts,
)
from odoo_env.modules.repositories.infrastructure.gateways.development_files import (
    ComposeFiles,
)
from odoo_env.modules.repositories.infrastructure.gateways.development_odoo import ComposeOdoo
from odoo_env.modules.repositories.infrastructure.gateways.folder import RepositoryFile
from odoo_env.platform.command import Command


def init() -> None:
    config = read_config(Path.cwd())
    root = config.root
    checkouts = DevelopmentCheckouts(
        Command("git", cwd=root, env=git_environment()), siblings=root.parent,
        clones=root / "repos", url=config.repos_url, branch=config.odoo_version)
    interactor = InitializeDevelopment(
        FetchRepositoriesInteractor(RepositoryFile(root / "repos.txt"), checkouts),
        ComposeFiles(root, odoo_options(config.odoo_version)),
        ComposeOdoo(Command("docker", "compose", cwd=root)))
    InitializeDevelopmentController(interactor, root).run()


if __name__ == "__main__":
    execute(init, {}, "Run make init again.")
