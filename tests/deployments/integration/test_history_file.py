import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import common  # noqa: F401
from odoo_env.modules.deployments.domain.release import Production, Release
from odoo_env.modules.deployments.infrastructure.gateways.history_file import HistoryFile

RELEASE = Release("2027-01-01_010000", "odoo@sha256:" + "a" * 64, {"Flujen/mine": "1" * 40}, ())


class TestHistoryFile(unittest.TestCase):
    def test_what_is_done_does_not_fail_because_of_it(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "history.log"
            HistoryFile(path, "ana").add("init", Production(RELEASE, "odoo_1"))
            self.assertIn(f"ana init release={RELEASE.id} Flujen/mine@", path.read_text())

            shown = io.StringIO()
            with contextlib.redirect_stderr(shown):
                # A folder cannot be written
                HistoryFile(Path(work), "ana").add("init", Production(RELEASE, "odoo_1"))
            self.assertIn("WARNING", shown.getvalue())
            self.assertIn("ana init", shown.getvalue())
