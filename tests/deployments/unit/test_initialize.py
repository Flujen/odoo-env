import unittest

from fakes import CURRENT, Server
from odoo_env.shared.failure import Failure


class TestInitialize(unittest.TestCase):
    def test_creates_production_without_starting_it(self):
        server = Server()
        production = server.initialize().initialize("secret")
        self.assertEqual(production, server.current_production)
        self.assertEqual({production.database}, server.databases)
        self.assertIsNone(server.running)
        self.assertEqual("init", server.history[0][0])

    def test_does_not_touch_one_that_exists(self):
        server = Server(CURRENT)
        with self.assertRaises(Failure) as raised:
            server.initialize().initialize("secret")
        self.assertEqual("ALREADY_INITIALIZED", raised.exception.reason)
        self.assertEqual((CURRENT.database, {CURRENT.database}),
                         (server.running, server.databases))

    def test_leaves_nothing_when_it_fails(self):
        for step in ("fetch", "build", "create"):
            with self.subTest(step):
                server = Server(fail={step: Failure("COMMAND_FAILED")})
                with self.assertRaises(Failure):
                    server.initialize().initialize("secret")
                self.assertEqual((None, set()), (server.current_production, server.databases))
