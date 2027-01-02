"""What the template promises without running Odoo: what it generates, how it prepares the
modules, and the update."""

import os

from common import TEMPLATE, TemplateCase, add_module, append, commit, output, run

VERSIONS = ("18.0", "19.0", "20.0")
# Instead of Docker: writes what it is asked, and answers what the test says
DOCKER = """#!/usr/bin/env python3
import os
import sys
with open(os.environ["DOCKER_LOG"], "a") as log:
    print(*sys.argv[1:], file=log)
if "exec" in sys.argv:
    print(os.environ.get("DATABASE", ""))
"""


class TestTemplate(TemplateCase):
    def test_create_uses_the_answers(self):
        for version in VERSIONS:
            for environment in ("development", "production"):
                with self.subTest(version, environment=environment):
                    name = f"{environment}-{version[:2]}"
                    env = self.new_env(name, version, environment)
                    self.assertIn(f"name: {name}\n", (env / "compose.yaml").read_text())
                    self.assertIn(f"odoo:{version}\n", (env / "Dockerfile").read_text())

    def test_each_environment_only_has_its_own(self):
        code = {}
        for environment, own, other in (
            ("development", "make up", "make backup"), ("production", "make backup", "--dev=all"),
        ):
            env = self.new_env(environment, "19.0", environment)
            files = {str(path.relative_to(env)): path.read_text()
                     for path in env.rglob("*") if path.is_file()}
            self.assertIn(own, self.make(env)[1])
            self.assertFalse([name for name, text in files.items() if other in text])
            code[environment] = {name for name in files if name.startswith("src/")}
        self.assertFalse([name for name in code["development"]
                          if "backup" in name or "deployments" in name or "production" in name])
        self.assertFalse([name for name in code["production"] if "development" in name])
        # Nothing of the template is left without an environment that uses it
        everything = {str(path.relative_to(self.src / "template"))
                      for path in (self.src / "template/src").rglob("*.py")}
        self.assertEqual(everything, code["development"] | code["production"])

    def test_commands_before_init(self):
        env = self.new_env("env", "19.0")
        self.assertIn("Run make init first", self.make_without_docker(env, "up")[1])
        self.assertEqual("", self.asked())
        env = self.new_env("production", "19.0", "production")
        for command in ("up", "backup"):
            self.assertIn("Run make init first", self.make_without_docker(env, command)[1])
        self.assertIn("There are no backups yet", self.make_without_docker(env, "restore")[1])
        self.assertEqual("", self.asked())

    def test_does_not_invent_the_password_of_a_database_that_exists(self):
        env = self.new_env("production", "19.0", "production")
        (env / "production.json").write_text("{}")
        (env / ".env").write_text("ODOO_PORT=8070\n")
        for command in ("up", "backup", "restore"):
            self.assertIn("DB_PASSWORD is missing", self.make_without_docker(env, command)[1])
        self.assertEqual("ODOO_PORT=8070\n", (env / ".env").read_text())
        self.assertEqual("", self.asked())
        # It can always be stopped
        self.assertEqual(0, self.make_without_docker(env, "stop")[0])
        self.assertEqual("compose stop\n", self.asked())

    def test_logs_of_one_or_all(self):
        env = self.new_env("env", "19.0")
        for arguments, expected in (((), ""), (("odoo",), "odoo"), (("db",), "db")):
            (self.work / "docker.log").unlink(missing_ok=True)
            status, log = self.make_without_docker(env, "logs", *arguments)
            self.assertEqual(0, status, log)
            self.assertEqual(f"compose logs --follow {expected}".strip() + "\n", self.asked())

    def make_without_docker(self, env, *arguments, **variables):
        tool = self.work / "bin/docker"
        tool.parent.mkdir(exist_ok=True)
        tool.write_text(DOCKER)
        tool.chmod(0o755)
        return self.make(env, *arguments, DOCKER_LOG=str(self.work / "docker.log"),
                         PATH=f"{tool.parent}:{os.environ['PATH']}", **variables)

    def asked(self):
        log = self.work / "docker.log"
        return log.read_text() if log.exists() else ""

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
        (mine / "repos.txt").write_text("# A comment\n\nFlujen/lib\n")
        (mine / "requirements.txt").write_text("phonenumbers\n")
        lib = self.remote("Flujen", "lib", "19.0", "lib_module")
        (lib / "requirements.txt").write_text("pyfiglet\n")
        commit(lib)
        append(env / "repos.txt", "Flujen/mine\n")

        status, log = self.make_without_docker(env, "init")
        self.assertEqual(0, status, log)
        self.assertIn("Flujen/mine: ../mine\nFlujen/lib: repos/lib\n", log)
        override = (env / "compose.override.yaml").read_text()
        for expected in ('"./../mine:/mnt/repos/mine:ro"',
                         '"./repos/lib:/mnt/repos/lib:ro"',
                         "addons_path = /mnt/extra-addons,/mnt/repos/mine,/mnt/repos/lib\n"):
            self.assertIn(expected, override)
        requirements = (env / "requirements.txt").read_text()
        self.assertIn("phonenumbers\n", requirements)
        self.assertIn("pyfiglet\n", requirements)

        # Nothing that it writes can be committed
        commit(env)
        files = output("git", "ls-files", cwd=env)[1].split()
        self.assertFalse({"compose.override.yaml", "requirements.txt", "repos/lib"}
                         & set(files))

        # The next time it brings what is new
        (lib / "new.txt").write_text("")
        commit(lib)
        self.assertIn("--init base", self.asked())
        (self.work / "docker.log").unlink()
        self.make_without_docker(env, "init", DATABASE="1")
        self.assertIn("compose build\n", self.asked())
        self.assertNotIn("--init", self.asked())
        self.assertTrue((env / "repos/lib/new.txt").exists())

    def test_stops_a_wrong_list(self):
        env = self.new_env("env", "19.0")
        commit(self.remote("Flujen", "web", "19.0", "one"))
        for lines, expected in (
            ("https://github.com/Flujen/web\n", "write owner/name, not https://github.com/Flujen/web"),
            ("Flujen/web\nOther/web\n", "Flujen/web and Other/web would use the same folder"),
            ("Flujen/missing\n", "ERROR: This failed: git clone"),
        ):
            with self.subTest(lines):
                (env / "repos.txt").write_text(lines)
                status, log = self.make_without_docker(env, "init")
                self.assertNotEqual(0, status, log)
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
        append(env / "repos.txt", "Flujen/web\n")
        dockerfile = (env / "Dockerfile").read_text()
        (env / "Dockerfile").write_text(
            dockerfile.replace("COPY req", "RUN apt-get install my-package\nCOPY req", 1))
        commit(env)
        run("copier", "update", "--defaults", "--quiet", cwd=env)
        for name, expected in ((".copier-answers.yml", "_commit: v999.0.0"),
                               (".gitignore", "added-by-the-next-version"),
                               ("repos.txt", "Flujen/web"), ("Dockerfile", "my-package"),
                               ("Makefile", "make init"),
                               (".copier-answers.yml", "environment: development")):
            self.assertIn(expected, (env / name).read_text())
        self.assertFalse((env / "repos.py").exists())
        status, log = output("git", "grep", "-nE", "^(<<<<<<<|>>>>>>>) ", cwd=env)
        self.assertEqual(1, status, log)
