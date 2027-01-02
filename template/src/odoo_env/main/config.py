"""The only place that reads the configuration."""

from __future__ import annotations

import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from odoo_env.shared.failure import Failure


@dataclass(frozen=True)
class Config:
    root: Path
    name: str
    odoo_version: str
    repos_url: str
    port: int
    user: str


def read_config(root: Path) -> Config:
    values = {**read_env_file(root / ".env"), **os.environ}
    port = values.get("ODOO_PORT", "8069")
    if not re.fullmatch(r"\d{1,5}", port):
        raise Failure("INVALID_SETTING", name="ODOO_PORT")
    for name in ("ENV_NAME", "ODOO_VERSION"):
        if not values.get(name):
            raise Failure("INVALID_SETTING", name=name)
    return Config(
        root=root,
        name=values["ENV_NAME"],
        odoo_version=values["ODOO_VERSION"],
        repos_url=values.get("REPOS_URL", "https://github.com"),
        port=int(port),
        # The person, also behind sudo
        user=values.get("SUDO_USER") or values.get("USER") or str(os.getuid()),
    )


def git_environment() -> dict[str, str]:
    # A question for a user would wait forever: its text is not shown
    return {"GIT_TERMINAL_PROMPT": "0"}


def odoo_options(odoo_version: str) -> tuple[str, ...]:
    """The configuration that both environments share."""
    # The manager of databases lets anyone try the master password
    options = ("list_db = False", "http_interface = 0.0.0.0")
    # Only 18.0 loads the demo data unless it is told not to
    return (*options, "without_demo = True") if odoo_version == "18.0" else options


def prepare_database_password(root: Path, database_exists: bool) -> None:
    """In .env, where Docker Compose reads it. Nobody needs to know it."""
    path = root / ".env"
    if read_env_file(path).get("DB_PASSWORD"):
        return
    if database_exists:
        # PostgreSQL only takes it when it is created: another one would not open it
        raise Failure("PASSWORD_LOST")
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if text and not text.endswith("\n"):
        text += "\n"
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(f"{text}DB_PASSWORD={secrets.token_hex(24)}\n", encoding="utf-8")


def read_env_file(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    pairs = [line.partition("=") for line in lines if "=" in line and line.strip()[0] != "#"]
    return {name.strip(): value.strip().strip("\"'") for name, _, value in pairs}
