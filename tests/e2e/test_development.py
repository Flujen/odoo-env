"""Works in an environment as a person would: installs modules of two repositories, opens Odoo
and changes the code."""

import common
from common import CONTROLLER, OdooCase, add_module, append, commit, output, run


class TestDevelopment(OdooCase):
    environment = "development"

    def setUp(self):
        super().setUp()
        self.addCleanup(self.compose, "down", "--volumes", "--rmi", "local")

    def compose(self, *command):
        return output("docker", "compose", *command, cwd=self.env)[1]

    def test_works_with_the_modules_of_two_repositories(self):
        # Without repositories it also works, and they can be added later
        self.assertIn("It was created", self.assert_make("init"))
        mine = self.work / "mine"
        module = add_module(mine, "my_module", common.ODOO_VERSION, depends="lib_module")
        (module / "__init__.py").write_text("from . import main\n")
        (module / "main.py").write_text(CONTROLLER)
        (mine / "requirements.txt").write_text("pyfiglet\n")
        (mine / "repos.txt").write_text("Flujen/lib\n")
        commit(self.remote("Flujen", "lib", common.ODOO_VERSION, "lib_module"))
        append(self.env / "repos.txt", "Flujen/mine\n")
        run("chmod", "-R", "a+rX", str(self.work))
        self.assertIn("It already exists", self.assert_make("init"))

        self.assert_make("up")
        self.wait_for("/web/login", "password")
        odoo = self.session("admin")
        self.assertEqual([], odoo("ir.module.module", "search", [["demo", "=", True]]))
        self.install(odoo, "my_module")
        self.wait_for("/ping", "one pyfiglet")
        # A change in the code is seen without restarting
        (module / "main.py").write_text(CONTROLLER.replace("one", "two"))
        self.wait_for("/ping", "two pyfiglet")

        # Neither stopping nor removing the containers deletes the data
        for command in ("stop", "down"):
            self.assert_make(command)
            self.assertEqual("", self.compose("ps", "--quiet"))
            self.assert_make("up")
            self.wait_for("/ping", "two pyfiglet")
