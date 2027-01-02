from __future__ import annotations

import json
import os
import shutil
import zipfile
from pathlib import Path

from odoo_env.modules.backups.domain.backup import Backup
from odoo_env.shared.failure import Failure

DATA = "data.zip"
RELEASE = "release.json"


class DiskStorage:
    """A folder for each backup, with the zip of Odoo and the release that was running."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def begin(self, backup: Backup) -> Path:
        if (self._root / backup.id).exists():
            raise Failure("BACKUP_EXISTS", backup=backup.id)
        self._root.mkdir(exist_ok=True)
        self._close()
        partial = self._partial(backup)
        partial.mkdir(mode=0o700)
        return partial / DATA

    def finish(self, backup: Backup) -> None:
        partial = self._partial(backup)
        check(partial / DATA, backup.id)
        (partial / RELEASE).write_text(json.dumps(dict(backup.release), indent=2) + "\n",
                                       encoding="utf-8")
        # Also after a power cut: a restore deletes what it has just saved here
        for path in (partial / DATA, partial / RELEASE, partial):
            sync(path)
        partial.rename(self._root / backup.id)
        sync(self._root)

    def discard(self, backup: Backup) -> None:
        shutil.rmtree(self._partial(backup), ignore_errors=True)

    def ids(self) -> list[str]:
        self._close()
        return sorted(path.parent.name for path in self._root.glob(f"[0-9]*/{RELEASE}"))

    def find(self, backup_id: str) -> Backup:
        backup = Backup(backup_id, {})
        try:
            release = json.loads((self._root / backup.id / RELEASE).read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise Failure("BACKUP_NOT_FOUND", backup=backup_id) from None
        except ValueError:
            raise Failure("BACKUP_DAMAGED", backup=backup_id) from None
        return Backup(backup_id, release)

    def data(self, backup: Backup) -> Path:
        file = self._root / backup.id / DATA
        check(file, backup.id)
        return file

    def _close(self) -> None:
        """The data of the client: only for the user that runs the commands. In a new server
        someone made this folder by hand."""
        if self._root.exists():
            self._root.chmod(0o700)

    def _partial(self, backup: Backup) -> Path:
        return self._root / f".{backup.id}"


def sync(path: Path) -> None:
    """Waits until the disk has it."""
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def check(file: Path, backup_id: str) -> None:
    """Reads the whole file: Odoo loads a damaged one without always failing."""
    try:
        with zipfile.ZipFile(file) as archive:
            damaged = archive.testzip()
            end = b""
            with archive.open("dump.sql") as dump:
                while block := dump.read(1 << 20):
                    end = (end + block)[-4096:]
    except (OSError, KeyError, EOFError, zipfile.BadZipFile):
        raise Failure("BACKUP_DAMAGED", backup=backup_id) from None
    # What PostgreSQL writes when it gets to the end
    if damaged or b"PostgreSQL database dump complete" not in end:
        raise Failure("BACKUP_DAMAGED", backup=backup_id)
