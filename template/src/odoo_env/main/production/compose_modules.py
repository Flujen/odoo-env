"""Gives each piece the tools it needs. Nothing else creates them."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from odoo_env.main.config import (
    Config,
    git_environment,
    odoo_options,
    prepare_database_password,
)
from odoo_env.modules.backups.application.interactors.create_backup import CreateBackupInteractor
from odoo_env.modules.backups.application.interactors.load_backup import LoadBackupInteractor
from odoo_env.modules.backups.application.interactors.read_backups import ReadBackupsInteractor
from odoo_env.modules.backups.infrastructure.gateways.disk_storage import DiskStorage
from odoo_env.modules.backups.infrastructure.gateways.odoo_copier import OdooCopier
from odoo_env.modules.deployments.application.interactors.back_up import BackUp
from odoo_env.modules.deployments.application.interactors.initialize import Initialize
from odoo_env.modules.deployments.application.interactors.restore import Restore
from odoo_env.modules.deployments.application.interactors.start import Start
from odoo_env.modules.deployments.infrastructure.controllers.back_up import BackUpController
from odoo_env.modules.deployments.infrastructure.controllers.initialize import (
    InitializeController,
)
from odoo_env.modules.deployments.infrastructure.controllers.restore import RestoreController
from odoo_env.modules.deployments.infrastructure.controllers.start import StartController
from odoo_env.modules.deployments.infrastructure.gateways.backups import BackupsGateway
from odoo_env.modules.deployments.infrastructure.gateways.compose_site import ComposeSite
from odoo_env.modules.deployments.infrastructure.gateways.docker_images import DockerImages
from odoo_env.modules.deployments.infrastructure.gateways.history_file import HistoryFile
from odoo_env.modules.deployments.infrastructure.gateways.odoo_databases import OdooDatabases
from odoo_env.modules.deployments.infrastructure.gateways.repositories_code import (
    RepositoriesCode,
)
from odoo_env.modules.deployments.infrastructure.gateways.state_file import StateFile
from odoo_env.modules.deployments.infrastructure.presenters.progress import ConsoleProgress
from odoo_env.modules.repositories.application.interactors.fetch_repositories import (
    FetchRepositoriesInteractor,
)
from odoo_env.modules.repositories.infrastructure.gateways.folder import RepositoryFile
from odoo_env.modules.repositories.infrastructure.gateways.server_checkouts import ServerCheckouts
from odoo_env.platform.command import Command
from odoo_env.platform.odoo import OdooJob

# How long Odoo may take to open: a big database in a small server is slow
SECONDS_TO_OPEN = 300
STATE = "production.json"


def new_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")


class Production:
    """The commands of production."""

    def __init__(self, config: Config) -> None:
        name = config.name
        root = config.root
        url = f"http://127.0.0.1:{config.port}"
        git = Command("git", cwd=root, env=git_environment())
        docker = Command("docker", cwd=root)
        compose = Command("docker", "compose", cwd=root)
        self.compose = compose
        self.prepare = lambda: prepare_database_password(root, (root / STATE).exists())
        odoo = OdooJob(docker, compose, f"{name}-job")

        storage = DiskStorage(root / "backups")
        copier = OdooCopier(odoo)
        read_backups = ReadBackupsInteractor(storage)
        backups = BackupsGateway(name, CreateBackupInteractor(storage, copier, new_id),
                                 read_backups, LoadBackupInteractor(storage, copier))

        clones = root / "repos"
        code = RepositoriesCode(FetchRepositoriesInteractor(
            RepositoryFile(root / "repos.txt"),
            ServerCheckouts(git, clones, config.repos_url, config.odoo_version)))
        images = DockerImages(docker, name, config.odoo_version, root / "Dockerfile", clones,
                              odoo_options(config.odoo_version))
        databases = OdooDatabases(odoo, compose, name)
        site = ComposeSite(compose, name, url, SECONDS_TO_OPEN)
        state = StateFile(root / STATE)
        history = HistoryFile(root / "history.log", config.user)
        progress = ConsoleProgress()

        self.init = InitializeController(
            Initialize(code, images, databases, state, history, progress, new_id),
            lambda: secrets.token_urlsafe(12))
        self.up = StartController(Start(code, images, site, state, progress), url)
        self.backup = BackUpController(BackUp(backups, state, progress))
        self.restore = RestoreController(
            Restore(backups, code, images, databases, site, state, history, progress, new_id),
            name, url, read_backups.ids, input)
