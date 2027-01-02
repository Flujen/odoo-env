from __future__ import annotations

from typing import Callable

from odoo_env.modules.deployments.application.interactors.restore import Restore, Restored
from odoo_env.shared.failure import Failure


class RestoreController:
    def __init__(self, interactor: Restore, name: str, url: str,
                 backup_ids: Callable[[], list[str]], ask: Callable[[str], str]) -> None:
        self._interactor = interactor
        self._name = name
        self._url = url
        self._backup_ids = backup_ids
        self._ask = ask

    def run(self) -> None:
        backup_id = self._choose()
        if self._interactor.replaces_production():
            self._confirm(f"The data and the code of production go back to {backup_id}.")
        try:
            restored = self._interactor.restore(backup_id)
        except Failure as failure:
            if failure.reason != "CURRENT_NOT_SAVED":
                raise
            print(failure.details.get("log", ""))
            self._confirm("What runs now could not be backed up. Its database is kept in the "
                          "server if you go on.")
            restored = self._interactor.restore(backup_id, save_current=False)
        self._show(restored, backup_id)

    def _choose(self) -> str:
        ids = sorted(self._backup_ids(), reverse=True)
        if not ids:
            raise Failure("NO_BACKUPS")
        print("The backups, from the newest, with their UTC time:")
        for number, backup_id in enumerate(ids, 1):
            print(f"  {number}. {backup_id}")
        answer = self._answer("Number of the one to restore: ")
        if answer not in map(str, range(1, len(ids) + 1)):
            raise Failure("CANCELLED")
        return ids[int(answer) - 1]

    def _answer(self, question: str) -> str:
        try:
            return self._ask(question).strip()
        except EOFError:
            raise Failure("CANCELLED") from None

    def _confirm(self, warning: str) -> None:
        if self._answer(f"{warning}\nWrite {self._name} to go on: ") != self._name:
            raise Failure("CANCELLED")

    def _show(self, restored: Restored, backup_id: str) -> None:
        print(f"Production is as in {backup_id}, at {self._url}")
        if restored.saved_as:
            print(f"What it had before is in the backup {restored.saved_as}")
        if restored.kept_database:
            print(f"The database it had before is still in the server: {restored.kept_database}")
