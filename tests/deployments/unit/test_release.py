import unittest

from fakes import OLD
from odoo_env.modules.deployments.infrastructure.gateways.release_data import from_data, to_data
from odoo_env.shared.failure import Failure


class TestRelease(unittest.TestCase):
    def test_is_the_same_after_a_backup(self):
        self.assertEqual(OLD, from_data(to_data(OLD)))
        libraries = ["a.b-c==1!2.0.post1+own", "old===2004d", "mine @ git+https://host/mine@1f"]
        self.assertEqual(tuple(libraries),
                         from_data({**to_data(OLD), "libraries": libraries}).libraries)

    def test_stops_one_that_would_run_something_else(self):
        for change in ({"id": "../other"}, {"odoo_image": "other/odoo:latest"},
                       {"commits": {"Flujen/mine": "--upload-pack=x"}},
                       {"libraries": ["--index-url=http://other"]}, {"libraries": None},
                       {"libraries": ["mine==1 --index-url=http://other"]},
                       {"libraries": ["mine>=1"]}, {"libraries": ["http://other/mine.whl"]}):
            with self.subTest(change), self.assertRaises(Failure):
                from_data({**to_data(OLD), **change})
