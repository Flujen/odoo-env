"""The code of production, with real repositories of git."""

from common import TemplateCase, add_module, commit, output
from odoo_env.modules.repositories.domain.repository import Repository
from odoo_env.modules.repositories.infrastructure.gateways.server_checkouts import ServerCheckouts
from odoo_env.platform.command import Command

MINE = Repository("Flujen", "mine")


class TestServerCheckouts(TemplateCase):
    def setUp(self):
        super().setUp()
        self.origin = self.remote("Flujen", "mine", "19.0", "my_module")
        commit(self.origin)
        self.first = self.head(self.origin)
        self.clones = self.work / "server/repos"
        self.checkouts = ServerCheckouts(Command("git", cwd=self.work), self.clones,
                                         f"file://{self.work}/remotes", "19.0")

    def head(self, repo):
        return output("git", "rev-parse", "HEAD", cwd=repo)[1].strip()

    def test_brings_the_latest_and_goes_back_to_a_commit(self):
        self.assertEqual(self.first, self.checkouts.get(MINE, None).commit)
        add_module(self.origin, "other", "19.0")
        commit(self.origin)
        latest = self.checkouts.get(MINE, None)
        self.assertEqual(self.head(self.origin), latest.commit)
        self.assertTrue((latest.folder / "other").exists())
        before = self.checkouts.get(MINE, self.first)
        self.assertEqual(self.first, before.commit)
        self.assertFalse((before.folder / "other").exists())

    def test_what_someone_left_there_does_not_reach_production(self):
        add_module(self.clones.parent / "mine", "next_to_it", "19.0")
        folder = self.checkouts.get(MINE, None).folder
        manifest = folder / "my_module/__manifest__.py"
        manifest.write_text("changed by hand")
        add_module(folder, "by_hand", "19.0")
        folder = self.checkouts.get(MINE, None).folder
        self.assertEqual(self.clones / "mine", folder)
        self.assertNotIn("changed by hand", manifest.read_text())
        self.assertEqual([manifest], list(folder.glob("*/__manifest__.py")))
