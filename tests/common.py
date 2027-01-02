"""What the tests share."""

import http.cookiejar
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent
# The one of tests/run.py
ODOO_VERSION = ""

# The code of an environment, without leaving anything in the template
sys.dont_write_bytecode = True
sys.path.insert(0, str(TEMPLATE / "template/src"))


def run(*command, cwd=None, **options):
    # Without input, an unexpected question fails instead of waiting for an answer
    return subprocess.run(command, cwd=cwd, check=True, stdin=subprocess.DEVNULL, **options)


def output(*command, cwd=None, text="", **options):
    """Runs a command that may fail. Returns its exit code and everything it shows."""
    result = subprocess.run(
        command, cwd=cwd, input=text, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", **options)
    return result.returncode, result.stdout


def commit(repo, message="test"):
    git = ("git", "-c", "user.name=test", "-c", "user.email=test@example.com",
           "-c", "commit.gpgsign=false")
    run(*git, "add", "-A", cwd=repo)
    run(*git, "commit", "--quiet", "--no-verify", "-m", message, cwd=repo)


def append(path, text):
    with open(path, "a") as file:
        file.write(text)


# A page of a module, that needs a library
CONTROLLER = """from odoo import http


class Ping(http.Controller):
    @http.route("/ping", auth="public")
    def ping(self):
        import pyfiglet
        return "one " + pyfiglet.__name__
"""


def add_module(repo, name, version, depends="base"):
    """Writes the smallest module that Odoo installs."""
    module = repo / name
    module.mkdir(parents=True)
    (module / "__manifest__.py").write_text(
        f'{{"name": "{name}", "version": "{version}.1.0.0", "author": "Flujen",\n'
        f' "license": "LGPL-3", "depends": ["{depends}"]}}\n')
    (module / "__init__.py").write_text("")
    return module


class TemplateCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        # Copied without .git to test the current content and not the last tag
        self.src = self.work / "src"
        shutil.copytree(TEMPLATE / "template", self.src / "template",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(TEMPLATE / "copier.yml", self.src)

    def new_env(self, name, version, environment="development"):
        env = self.work / name
        run("copier", "copy", "--defaults", "--quiet", "-d", f"odoo_version={version}",
            "-d", f"environment={environment}", str(self.src), str(env))
        return env

    def remote(self, owner, name, version, module, **options):
        """A repository to clone, served from disk."""
        remote = self.work / f"remotes/{owner}/{name}.git"
        add_module(remote, module, version, **options)
        run("git", "init", "--quiet", "-b", version, cwd=remote)
        return remote

    def make(self, env, *arguments, text="", **variables):
        environment = {**os.environ, "REPOS_URL": f"file://{self.work}/remotes", **variables}
        return output("make", *arguments, cwd=env, text=text, env=environment)


class OdooCase(TemplateCase):
    """An environment with its own name and port: what runs in Docker is found by them."""

    environment = ""
    database = "odoo"

    def setUp(self):
        super().setUp()
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            self.port = str(server.getsockname()[1])
        self.url = f"http://127.0.0.1:{self.port}"
        self.env = self.new_env(f"odoo-env-test-{os.getpid()}", ODOO_VERSION,
                                self.environment)

    def make(self, env, *arguments, **options):
        return super().make(env, *arguments, ODOO_PORT=self.port, **options)

    def assert_make(self, *arguments, **options):
        status, log = self.make(self.env, *arguments, **options)
        self.assertEqual(0, status, log[-6000:])
        return log

    def wait_for(self, path, expected):
        for _ in range(60):
            try:
                with urllib.request.urlopen(self.url + path, timeout=10) as response:
                    page = response.read().decode()
                if expected in page:
                    return
            except OSError as error:
                page = str(error)
            time.sleep(1)
        self.fail(f"{path} does not show {expected!r}: {page[:500]}")

    def session(self, password):
        """Enters as a person. Returns how to call Odoo, or nothing if it is not allowed."""
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

        def call(path, **params):
            request = urllib.request.Request(
                self.url + path, json.dumps({"jsonrpc": "2.0", "params": params}).encode(),
                {"Content-Type": "application/json"})
            with opener.open(request, timeout=120) as response:
                answer = json.load(response)
            if "error" in answer and path != "/web/session/authenticate":
                self.fail(answer["error"])
            return answer.get("result")

        user = call("/web/session/authenticate", db=self.database, login="admin",
                    password=password)
        if not user or not user.get("uid"):
            return None
        return lambda model, method, *arguments: call(
            f"/web/dataset/call_kw/{model}/{method}", model=model, method=method,
            args=arguments, kwargs={})

    def install(self, odoo, name):
        """What the buttons of Apps do."""
        odoo("ir.module.module", "update_list")
        modules = odoo("ir.module.module", "search", [["name", "=", name]])
        odoo("ir.module.module", "button_immediate_install", modules)
