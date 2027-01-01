#!/usr/bin/env python3
"""Starts a generated environment and works in it as a person would: installs modules of two
repositories, opens Odoo and changes the code. Needs copier, git and Docker.

Usage: tests/test_odoo.py 19.0
"""

import os
import socket
import sys
import time
import unittest
import urllib.error
import urllib.request

from common import TemplateCase, add_module, append, commit, output, run

VERSION = ""
CONTROLLER = """from odoo import http


class Ping(http.Controller):
    @http.route("/ping", auth="public")
    def ping(self):
        import pyfiglet
        return "one " + pyfiglet.__name__
"""


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


class TestOdoo(TemplateCase):
    def setUp(self):
        super().setUp()
        port = free_port()
        self.url = f"http://127.0.0.1:{port}"
        # The name has to be its own: the containers and the data are found by it
        self.env = self.new_env(f"odoo-env-test-{os.getpid()}", VERSION)
        self.environment = {**os.environ, "ODOO_PORT": str(port)}

    def compose(self, *command):
        return output("docker", "compose", *command, cwd=self.env, env=self.environment)

    def assert_compose(self, *command):
        status, log = self.compose(*command)
        self.assertEqual(0, status, log[-6000:])
        return log

    def start(self):
        self.addCleanup(self.compose, "down", "--volumes", "--rmi", "local")
        status, log = self.prepare(self.env)
        self.assertEqual(0, status, log)

    def wait_for(self, path, expected):
        for _ in range(60):
            try:
                with urllib.request.urlopen(self.url + path, timeout=10) as response:
                    page = response.read().decode()
                if expected in page:
                    return
            except (urllib.error.URLError, OSError) as error:
                page = str(error)
            time.sleep(1)
        self.fail(f"{path} does not show {expected!r}: {page[:500]}\n"
                  + self.compose("logs", "odoo")[1][-6000:])

    def test_works_with_the_modules_of_two_repositories(self):
        mine = self.work / "mine"
        module = add_module(mine, "my_module", VERSION, depends="lib_module")
        (module / "__init__.py").write_text("from . import main\n")
        (module / "main.py").write_text(CONTROLLER)
        (mine / "requirements.txt").write_text("pyfiglet\n")
        (mine / "repos.txt").write_text("Flujen/lib\n")
        commit(self.remote("Flujen", "lib", VERSION, "lib_module"))
        append(self.env / "repos.txt", "Flujen/mine\n")
        run("chmod", "-R", "a+rX", str(self.work))
        self.start()

        log = self.assert_compose("run", "--rm", "odoo", "odoo", "-i", "my_module",
                                  "--stop-after-init")
        self.assertIn("Module my_module loaded", log)
        # With demo data in every version
        log = self.assert_compose("exec", "db", "psql", "-U", "odoo", "-d", "odoo", "-Atc",
                                  "SELECT name, demo FROM ir_module_module WHERE name = 'base'")
        self.assertIn("base|t", log)

        self.assert_compose("up", "--detach")
        self.wait_for("/web/login", "password")
        self.wait_for("/ping", "one pyfiglet")
        # A change in the code is seen without restarting
        (module / "main.py").write_text(CONTROLLER.replace("one", "two"))
        self.wait_for("/ping", "two pyfiglet")

    def test_starts_without_repositories(self):
        self.start()
        self.assert_compose("run", "--rm", "odoo", "odoo", "-i", "web", "--stop-after-init")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    VERSION = sys.argv.pop(1)
    unittest.main(verbosity=2)
