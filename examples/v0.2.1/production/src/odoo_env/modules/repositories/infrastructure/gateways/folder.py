from __future__ import annotations

from pathlib import Path

from odoo_env.modules.repositories.application.ports.output.checkouts import Checkout


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def read_checkout(folder: Path, commit: str = "") -> Checkout:
    return Checkout(
        folder=folder,
        commit=commit,
        repos=read_text(folder / "repos.txt"),
        requirements=read_text(folder / "requirements.txt"),
        has_modules=any(folder.glob("*/__manifest__.py")),
    )


class RepositoryFile:
    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> str:
        return read_text(self._path)
