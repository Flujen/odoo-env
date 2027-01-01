"""What both tests use."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent


def run(*command, cwd=None, **options):
    # Without input, an unexpected question fails instead of waiting for an answer
    return subprocess.run(command, cwd=cwd, check=True, stdin=subprocess.DEVNULL, **options)


def output(*command, cwd=None, **options):
    """Runs a command that may fail. Returns its exit code and everything it shows."""
    result = subprocess.run(
        command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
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
        shutil.copytree(TEMPLATE / "template", self.src / "template")
        shutil.copy(TEMPLATE / "copier.yml", self.src)

    def new_env(self, name, version):
        env = self.work / name
        run("copier", "copy", "--defaults", "--quiet", "-d", f"odoo_version={version}",
            str(self.src), str(env))
        return env

    def remote(self, owner, name, version, module, **options):
        """A repository to clone, served from disk."""
        remote = self.work / f"remotes/{owner}/{name}.git"
        add_module(remote, module, version, **options)
        run("git", "init", "--quiet", "-b", version, cwd=remote)
        return remote

    def prepare(self, env):
        environment = {**os.environ, "REPOS_URL": f"file://{self.work}/remotes"}
        return output(sys.executable, "repos.py", cwd=env, env=environment)
