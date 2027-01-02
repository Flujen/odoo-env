import unittest

from fakes import CURRENT, OLD, Server
from odoo_env.shared.failure import Failure

ID = "2027-01-01_020000"
NEW = "odoo_2027_01_03_010000"


class TestRestore(unittest.TestCase):
    def test_goes_back_to_the_data_and_the_code(self):
        server = Server(CURRENT)
        restored = server.restore().restore(ID)
        self.assertEqual(OLD.commits, server.fetched)
        self.assertEqual(OLD, server.current_production.release)
        self.assertEqual((NEW, {NEW}), (server.running, server.databases))
        self.assertEqual([CURRENT.database], server.saved)
        self.assertEqual(("2027-01-03_010001", ""), (restored.saved_as, restored.kept_database))
        self.assertEqual([("restore", OLD.id, ID)], server.history)

    def test_production_comes_back_when_any_step_fails(self):
        for step in ("check", "fetch", "build", "load", "stop", "save", "start"):
            for error in (Failure("COMMAND_FAILED"), OSError("full"), KeyboardInterrupt()):
                with self.subTest(step, error=type(error).__name__):
                    server = Server(CURRENT, fail={step: error})
                    with self.assertRaises(type(error)):
                        server.restore().restore(ID)
                    self.assertEqual(CURRENT, server.current_production)
                    self.assertEqual(CURRENT.database, server.running)
                    self.assertEqual({CURRENT.database}, server.databases)
                    self.assertEqual([], server.history)

    def test_in_an_empty_server(self):
        server = Server()
        restored = server.restore().restore(ID)
        self.assertEqual((NEW, ""), (server.running, restored.saved_as))

        server = Server(fail={"start": Failure("SITE_NOT_OPEN")})
        with self.assertRaises(Failure):
            server.restore().restore(ID)
        self.assertEqual((None, None, set()),
                         (server.running, server.current_production, server.databases))

    def test_what_is_not_saved_is_not_deleted(self):
        server = Server(CURRENT)
        restored = server.restore().restore(ID, save_current=False)
        self.assertEqual(CURRENT.database, restored.kept_database)
        self.assertEqual({CURRENT.database, NEW}, server.databases)

        # Nor is the restore a failure because the old database cannot be deleted
        server = Server(CURRENT, fail={"drop": Failure("COMMAND_FAILED")})
        self.assertEqual(CURRENT.database, server.restore().restore(ID).kept_database)
        self.assertEqual(NEW, server.running)

    def test_says_when_production_did_not_come_back(self):
        server = Server(CURRENT, fail={"load": Failure("COMMAND_FAILED", log="first"),
                                       "start": Failure("SITE_NOT_OPEN", log="second")})
        with self.assertRaises(Failure) as raised:
            server.restore().restore(ID)
        self.assertEqual("NOT_RECOVERED", raised.exception.reason)
        self.assertEqual("first\nsecond", raised.exception.details["log"])

    def test_one_step_that_fails_does_not_stop_the_others(self):
        server = Server(CURRENT, fail={"save": Failure("COMMAND_FAILED"),
                                       "start": OSError("full")})
        with self.assertRaises(Failure):
            server.restore().restore(ID)
        self.assertEqual((CURRENT.database, {CURRENT.database}),
                         (server.running, server.databases))
