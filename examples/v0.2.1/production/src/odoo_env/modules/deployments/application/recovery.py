from __future__ import annotations

from typing import Callable

from odoo_env.shared.failure import Failure
from odoo_env.shared.interruptions import uninterrupted


def undo(error: BaseException, *steps: Callable[[], None]) -> None:
    """Tries every step, even if one fails, and says so: production may not be running."""
    failures = []
    with uninterrupted():
        for step in steps:
            try:
                step()
            except Failure as failure:
                failures.append(failure.details.get("log", failure.reason))
            except Exception as failure:  # A full disk, for example
                failures.append(str(failure))
    if failures:
        cause = error.details.get("log", error.reason) if isinstance(error, Failure) else ""
        raise Failure("NOT_RECOVERED", log="\n".join([cause, *failures])) from error
