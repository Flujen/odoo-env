#!/usr/bin/env python3
"""Tests what the template promises without running Odoo: what it generates, how it
prepares the modules, and the update. Needs copier and git.

Usage: tests/test_template.py
"""

import unittest

from common import TEMPLATE, TemplateCase, add_module, append, commit, output, run

VERSIONS = ("18.0", "19.0", "20.0")


class TestTemplate(TemplateCase):
    def test_create_uses_the_answers(self):
        for version in VERSIONS:
            with self.subTest(version):
                env = self.new_env(f"env-{version[:2]}", version)
                self.assertIn(f"name: env-{version[:2]}\n", (env / "compose.yaml").read_text())
                self.assertIn(f"FROM odoo:{version}\n", (env / "Dockerfile").read_text())

    def test_stops_a_name_that_compose_does_not_accept(self):
        status, log = output("copier", "copy", "--defaults", "-d", "env_name=My Env",
                             str(self.src), str(self.work / "env"))
        self.assertNotEqual(0, status)
        self.assertIn("Use only lowercase letters", log)

    def test_prepares_the_repositories(self):
        """One next to the environment, and one to clone that the first one lists."""
        env = self.new_env("env", "19.0")
        run("git", "init", "--quiet", cwd=env)
        mine = self.work / "mine"
        add_module(mine, "my_module", "19.0")
        (mine / "repos.txt").write_text("# A comment\n\nOCA/lib\n")
        (mine / "requirements.txt").write_text("phonenumbers\n")
        lib = self.remote("OCA", "lib", "19.0", "lib_module")
        (lib / "requirements.txt").write_text("pyfiglet\n")
        commit(lib)
        append(env / "repos.txt", "Flujen/mine\n")

        status, log = self.prepare(env)
        self.assertEqual(0, status, log)
        self.assertIn("Flujen/mine: ../mine\nOCA/lib: repos/lib\n", log)
        override = (env / "compose.override.yaml").read_text()
        for expected in ('"./../mine:/mnt/repos/mine:ro"', '"./repos/lib:/mnt/repos/lib:ro"',
                         "addons_path = /mnt/extra-addons,/mnt/repos/mine,/mnt/repos/lib\n"):
            self.assertIn(expected, override)
        requirements = (env / "requirements.txt").read_text()
        self.assertIn("phonenumbers\n", requirements)
        self.assertIn("pyfiglet\n", requirements)

        # Nothing that it writes can be committed
        commit(env)
        files = output("git", "ls-files", cwd=env)[1].split()
        self.assertFalse({"compose.override.yaml", "requirements.txt", "repos/lib"} & set(files))

        # The next time it brings what is new
        (lib / "new.txt").write_text("")
        commit(lib)
        self.prepare(env)
        self.assertTrue((env / "repos/lib/new.txt").exists())

    def test_stops_a_wrong_list(self):
        env = self.new_env("env", "19.0")
        commit(self.remote("OCA", "web", "19.0", "one"))
        for lines, expected in (
            ("https://github.com/OCA/web\n", "write owner/name, not https://github.com/OCA/web"),
            ("OCA/web\nFlujen/web\n", "OCA/web and Flujen/web would use the same folder"),
            ("OCA/missing\n", "ERROR: git clone"),
        ):
            with self.subTest(lines):
                (env / "repos.txt").write_text(lines)
                status, log = self.prepare(env)
                self.assertEqual(1, status, log)
                self.assertIn(expected, log)

    def test_update_keeps_the_changes_of_the_environment(self):
        """From the last published version to the current content."""
        versions = self.work / "versions"
        run("git", "clone", "--quiet", str(TEMPLATE), str(versions))
        last = output("git", "describe", "--tags", "--abbrev=0", cwd=versions)
        if last[0]:
            self.skipTest("no version is published yet")
        run("git", "rm", "-r", "--quiet", "template", "copier.yml", cwd=versions)
        run("cp", "-R", f"{self.src}/template", f"{self.src}/copier.yml", str(versions))
        append(versions / "template/.gitignore", "added-by-the-next-version\n")
        commit(versions)
        run("git", "tag", "v999.0.0", cwd=versions)

        env = self.work / "env"
        run("copier", "copy", "--defaults", "--quiet", "--vcs-ref", last[1].strip(),
            str(versions), str(env))
        run("git", "init", "--quiet", cwd=env)
        append(env / "repos.txt", "OCA/web\n")
        append(env / "Dockerfile", "# A note\n")
        commit(env)
        run("copier", "update", "--defaults", "--quiet", cwd=env)
        for name, expected in ((".copier-answers.yml", "_commit: v999.0.0"),
                               (".gitignore", "added-by-the-next-version"),
                               ("repos.txt", "OCA/web"), ("Dockerfile", "# A note")):
            self.assertIn(expected, (env / name).read_text())
        status, log = output("git", "grep", "-nE", "^(<<<<<<<|>>>>>>>) ", cwd=env)
        self.assertEqual(1, status, log)


if __name__ == "__main__":
    unittest.main(verbosity=2)
