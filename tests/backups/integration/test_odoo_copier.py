"""What is attached while the backup is being made."""

import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import common  # noqa: F401
from odoo_env.modules.backups.infrastructure.gateways.odoo_copier import ADD_FILES


class TestAddFiles(unittest.TestCase):
    def test_adds_what_is_missing_or_half_copied(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        work = Path(temporary.name)
        folder = work / "odoo_1"
        (folder / "aa").mkdir(parents=True)
        for name in ("same", "half", "late"):
            (folder / "aa" / name).write_text(f"all of {name}")
        data = work / "data.zip"
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("dump.sql", "data")
            archive.writestr("filestore/aa/same", "all of same")
            archive.writestr("filestore/aa/half", "all")
            archive.writestr("filestore/aa/deleted", "before")

        for _ in range(2):  # The second time there is nothing to add
            subprocess.run([sys.executable, "-c", ADD_FILES, str(data), str(folder)], check=True,
                           stderr=subprocess.DEVNULL)
        with zipfile.ZipFile(data) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(6, len(archive.namelist()))
            # As Odoo does
            archive.extractall(work / "restored", archive.namelist())
        restored = {path.name: path.read_text() for path in (work / "restored").rglob("*")
                    if path.is_file()}
        self.assertEqual({"dump.sql": "data", "same": "all of same", "half": "all of half",
                          "late": "all of late", "deleted": "before"}, restored)

    def test_without_attached_files(self):
        with tempfile.TemporaryDirectory() as work:
            data = Path(work) / "data.zip"
            with zipfile.ZipFile(data, "w") as archive:
                archive.writestr("dump.sql", "data")
            subprocess.run([sys.executable, "-c", ADD_FILES, str(data), f"{work}/missing"],
                           check=True)
            self.assertEqual(["dump.sql"], zipfile.ZipFile(data).namelist())
