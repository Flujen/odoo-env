"""Backups in the disk, with a copier that writes what each test needs."""

import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import common  # noqa: F401
from odoo_env.modules.backups.application.interactors.create_backup import CreateBackupInteractor
from odoo_env.modules.backups.application.interactors.read_backups import ReadBackupsInteractor
from odoo_env.modules.backups.application.ports.input.backups import Site
from odoo_env.modules.backups.infrastructure.gateways.disk_storage import DiskStorage
from odoo_env.shared.failure import Failure

ID = "2027-01-01_030000"
COMPLETE = "data\n--\n-- PostgreSQL database dump complete\n--\n"


def zip_of(dump):
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr("dump.sql", dump)
        archive.writestr("filestore/aa/photo", "photo" * 1000)
    return file.getvalue()


class Copier:
    def __init__(self, data):
        self.data = data

    def dump(self, site, file):
        if isinstance(self.data, BaseException):
            file.write_bytes(b"half")
            raise self.data
        file.write_bytes(self.data)


class TestDiskStorage(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "backups"
        self.storage = DiskStorage(self.root)
        self.read = ReadBackupsInteractor(self.storage)

    def create(self, data):
        interactor = CreateBackupInteractor(self.storage, Copier(data), lambda: ID)
        return interactor.create(Site("image", "database"), {"id": "release"})

    def test_keeps_the_data_with_its_release(self):
        self.assertEqual(ID, self.create(zip_of(COMPLETE)))
        self.assertEqual([ID], self.read.ids())
        self.assertEqual({"id": "release"}, self.read.release(ID))
        self.assertEqual(0o700, self.root.stat().st_mode & 0o777)

    def test_what_is_not_complete_is_not_a_backup(self):
        whole = zip_of(COMPLETE)
        damaged = whole.replace(b"photophoto", b"photoXhoto", 1)
        for name, data in (("cut", whole[:-200]), ("empty", b""), ("damaged", damaged),
                           ("dump without its end", zip_of("data\n")),
                           ("Odoo fails", Failure("COMMAND_FAILED")),
                           ("interrupted", KeyboardInterrupt())):
            with self.subTest(name):
                with self.assertRaises((Failure, KeyboardInterrupt)):
                    self.create(data)
                self.assertEqual([], list(self.root.iterdir()))

    def test_what_the_disk_does_not_have_is_not_a_backup(self):
        with mock.patch("os.fsync", side_effect=OSError("full")), self.assertRaises(OSError):
            self.create(zip_of(COMPLETE))
        self.assertEqual([], list(self.root.iterdir()))

    def test_closes_a_folder_made_by_hand(self):
        for use in (self.read.ids, lambda: self.create(zip_of(COMPLETE))):
            self.root.mkdir(exist_ok=True)
            self.root.chmod(0o755)
            use()
            self.assertEqual(0o700, self.root.stat().st_mode & 0o777)

    def test_stops_a_backup_damaged_later(self):
        self.create(zip_of(COMPLETE))
        file = self.root / ID / "data.zip"
        file.write_bytes(file.read_bytes()[:500])
        with self.assertRaises(Failure) as raised:
            self.read.release(ID)
        self.assertEqual("BACKUP_DAMAGED", raised.exception.reason)

    def test_stops_an_id_that_is_another_folder(self):
        for backup_id in ("../backups", "", "2027-01-01_030001"):
            with self.subTest(backup_id), self.assertRaises(Failure) as raised:
                self.read.release(backup_id)
            self.assertEqual("BACKUP_NOT_FOUND", raised.exception.reason)
