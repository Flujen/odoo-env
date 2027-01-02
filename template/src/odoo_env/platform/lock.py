from __future__ import annotations

import fcntl
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from odoo_env.shared.failure import Failure


@contextmanager
def only_one(path: Path) -> Iterator[None]:
    """The system frees it when the command ends, however it ends."""
    with open(path, "w") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Failure("BUSY") from None
        yield
