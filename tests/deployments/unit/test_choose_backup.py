import contextlib
import io
import unittest

from fakes import CURRENT, Server
from odoo_env.modules.deployments.infrastructure.controllers.restore import RestoreController
from odoo_env.shared.failure import Failure

IDS = ["2027-01-01_020000", "2027-01-02_020000"]


class TestChooseBackup(unittest.TestCase):
    def run_with(self, *answers, current=CURRENT, ids=IDS):
        self.server = Server(current)
        answers = iter(answers)
        controller = RestoreController(self.server.restore(), "client", "http://x",
                                       lambda: ids, lambda question: next(answers))
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            controller.run()
        return shown.getvalue()

    def test_the_number_is_the_one_of_the_list(self):
        shown = self.run_with("2", "client")
        self.assertIn(f"  1. {IDS[1]}\n  2. {IDS[0]}\n", shown)
        self.assertEqual(IDS[0], self.server.history[0][2])

    def test_only_asks_to_confirm_when_there_is_something_to_replace(self):
        self.run_with("1", current=None)
        self.assertEqual(IDS[1], self.server.history[0][2])

    def test_anything_else_changes_nothing(self):
        for answers in (("0",), ("3",), ("-1",), ("",), (IDS[0],), ("1", "other")):
            with self.subTest(answers), self.assertRaises(Failure) as raised:
                self.run_with(*answers)
            self.assertEqual("CANCELLED", raised.exception.reason)
            self.assertEqual([], self.server.history)
        with self.assertRaises(Failure) as raised:
            self.run_with(ids=[])
        self.assertEqual("NO_BACKUPS", raised.exception.reason)
