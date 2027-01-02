import unittest

from fakes import CURRENT, NOW, Server
from odoo_env.shared.failure import Failure


class TestStart(unittest.TestCase):
    def setUp(self):
        self.server = Server(CURRENT)
        self.server.running = None

    def test_starts_what_there_is(self):
        self.server.start_command().start()
        self.assertEqual(CURRENT.database, self.server.running)
        self.assertIsNone(self.server.fetched)

    def test_builds_again_the_image_that_was_cleaned(self):
        self.server.images.clear()
        self.server.start_command().start()
        self.assertEqual(NOW.commits, self.server.fetched)
        self.assertEqual(({NOW.id}, CURRENT.database), (self.server.images, self.server.running))

    def test_does_not_start_without_its_image(self):
        self.server.images.clear()
        self.server.fail["build"] = Failure("COMMAND_FAILED")
        with self.assertRaises(Failure):
            self.server.start_command().start()
        self.assertIsNone(self.server.running)
