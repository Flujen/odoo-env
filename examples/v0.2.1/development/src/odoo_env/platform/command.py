from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import IO

from odoo_env.shared.failure import Failure
from odoo_env.shared.interruptions import are_ignored


class Command:
    """A tool of the computer. What it writes is only shown when it fails."""

    def __init__(self, *command: str, cwd: Path, env: Mapping[str, str] | None = None) -> None:
        self._command = command
        self._cwd = cwd
        self._env = dict(env or {})

    def __call__(self, *arguments: str, env: Mapping[str, str] | None = None,
                 stdin: IO[bytes] | None = None, stdout: IO[bytes] | None = None,
                 text: str = "") -> str:
        source = {"stdin": stdin} if stdin else {"input": text.encode()}
        try:
            result = subprocess.run(
                [*self._command, *arguments], cwd=self._cwd, stderr=subprocess.PIPE,
                stdout=stdout or subprocess.PIPE, env={**os.environ, **self._env, **(env or {})},
                # Docker listens to Ctrl-C even when it is told not to: this keeps it away
                start_new_session=are_ignored(), **source)
        except FileNotFoundError:
            raise Failure("TOOL_MISSING", tool=self._command[0]) from None
        output = (result.stdout or b"").decode("utf-8", "replace")
        if result.returncode:
            log = output + result.stderr.decode("utf-8", "replace")
            raise Failure("COMMAND_FAILED", log="\n".join(log.splitlines()[-60:]),
                          command=" ".join([*self._command[:1], *arguments[:3]]))
        return output
