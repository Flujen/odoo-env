from __future__ import annotations

from collections.abc import Mapping
from typing import IO

from odoo_env.shared.failure import Failure
from odoo_env.shared.runner import Runner


class OdooJob:
    """Runs a command of Odoo in a container of its own, next to the database."""

    def __init__(self, docker: Runner, compose: Runner, container: str) -> None:
        self._docker = docker
        self._compose = compose
        self._container = container

    def __call__(self, *arguments: str, image: str, entrypoint: str = "odoo",
                 env: Mapping[str, str] | None = None, stdin: IO[bytes] | None = None,
                 stdout: IO[bytes] | None = None, text: str = "") -> str:
        names = [word for name in (env or {}) for word in ("--env", name)]
        try:
            return self._compose(
                "run", "--rm", "--no-TTY", "--name", self._container, "--entrypoint",
                entrypoint, *names, "odoo", *arguments, stdin=stdin, stdout=stdout, text=text,
                env={**(env or {}), "ODOO_IMAGE": image, "ODOO_DATABASE": ""})
        except BaseException:
            # When it is interrupted the container goes on working in the database
            try:
                self._docker("rm", "--force", self._container)
            except Failure:
                pass
            raise
