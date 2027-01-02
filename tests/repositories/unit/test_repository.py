import unittest

import common  # noqa: F401
from odoo_env.modules.repositories.domain.repository import Repository, parse_list
from odoo_env.shared.failure import Failure


class TestRepository(unittest.TestCase):
    def test_reads_a_list_with_comments(self):
        text = "# One in each line\n\nFlujen/one # mine\n  Flujen/two\n"
        self.assertEqual(["Flujen/one", "Flujen/two"], [str(one) for one in parse_list(text)])

    def test_stops_what_is_not_a_repository(self):
        """The name is also a folder, so it must not lead to another place."""
        for text in ("one", "a/b/c", "https://github.com/a/b", "a/..", "a/.", "/b", "a/"):
            with self.subTest(text), self.assertRaises(Failure):
                Repository.parse(text)
