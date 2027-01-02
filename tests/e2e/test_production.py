"""The life of a production: it is created, saved, broken and recovered, also in a new server."""

import base64
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import common
from common import CONTROLLER, OdooCase, append, commit, output

# Tries it in each folder where Python and Odoo look for code
WRITE_CODE = """
import os, site, sys
import odoo
from odoo.modules.module import initialize_sys_path
odoo.tools.config.parse_config([])
initialize_sys_path()
# The last one is in the configuration, and Odoo skips it only because it is empty
folders = {*sys.path, *odoo.addons.__path__, odoo.tools.config.addons_data_dir,
           "/mnt/extra-addons"} - {""}
assert "/mnt/repos/mine" in folders, folders
if site.ENABLE_USER_SITE:
    folders.add(site.getusersitepackages())
done = []
for folder in folders:
    for path in (folder, f"{folder}/my_module"):
        try:
            os.makedirs(path, exist_ok=True)
            os.chmod(path, 0o700)  # Odoo closes its own, and can open it again
            open(f"{path}/evil.py", "w").close()
            done.append(path)
        except OSError:
            pass
print(done or "nowhere")
"""


class TestProduction(OdooCase):
    environment = "production"

    def setUp(self):
        super().setUp()
        self.name = self.env.name
        self.addCleanup(self.clean)
        self.origin = self.remote("Flujen", "mine", common.ODOO_VERSION, "my_module")
        (self.origin / "my_module/__init__.py").write_text("from . import main\n")
        (self.origin / "my_module/main.py").write_text(CONTROLLER)
        (self.origin / "requirements.txt").write_text("pyfiglet<1\n")
        commit(self.origin)
        append(self.env / "repos.txt", "Flujen/mine\n")

    def clean(self):
        for kind, *remove in (("container", "rm", "--force", "--volumes"), ("volume", "rm"),
                              ("network", "rm")):
            found = output("docker", kind, "ls", *(["--all"] if kind == "container" else []),
                           "--quiet", "--filter", f"label=com.docker.compose.project={self.name}")
            if found[1].split():
                output("docker", kind, *remove, *found[1].split())
        self.remove_images()

    def remove_images(self):
        images = output("docker", "image", "ls", "--format", "{{.Repository}}:{{.Tag}}",
                        self.name)[1].split()
        if images:
            output("docker", "image", "rm", "--force", *images)

    def assert_fails(self, expected, *arguments, **options):
        status, log = self.make(self.env, *arguments, **options)
        self.assertNotEqual(0, status, log)
        self.assertIn(expected, log)

    def sql(self, query, database="postgres"):
        status, log = output("docker", "exec", f"{self.name}-db-1", "psql", "-U",
                             "odoo", "-d", database, "-Atc", query)
        self.assertEqual(0, status, log)
        return log.split("\n")[:-1]

    def databases(self):
        return self.sql("SELECT datname FROM pg_database WHERE datname LIKE 'odoo\\_%'")

    @property
    def database(self):
        return self.databases()[0]

    def restore(self, backup, name=""):
        """What a person answers to go back to it."""
        backups = sorted((path.name for path in (self.env / "backups").iterdir()), reverse=True)
        return f"{backups.index(backup) + 1}\n{name}\n"

    def assert_is_closed(self):
        """What someone that gets into Odoo cannot do."""
        self.assertEqual(["odoo|f"], self.sql(
            "SELECT rolname, rolsuper FROM pg_roles WHERE rolcanlogin AND rolname = 'odoo'"))
        for command, expected in (
                # Run commands in the server of PostgreSQL
                (("psql", "-d", "postgres", "-c", "COPY (SELECT 1) TO PROGRAM 'true'"),
                 "permission denied"),
                # Enter as the one that can, with the password that Odoo has
                (("psql", "-U", "postgres", "-c", "SELECT 1"), "authentication failed"),
                # Leave code that runs after a restart
                (("python3", "-c", WRITE_CODE), "nowhere")):
            log = output("docker", "exec", f"{self.name}-odoo-1", *command)[1]
            self.assertIn(expected, log)

    def assert_client_works(self, company):
        self.wait_for("/ping", "one pyfiglet")
        odoo = self.session(self.password)
        self.assertEqual(company, odoo("res.company", "read", [1], ["name"])[0]["name"])
        # The attached files too, that are not in the database
        for file, content in self.files.items():
            self.wait_for(f"/web/content/{file}", content)
        self.assertEqual(1, len(self.databases()))

    def interrupt_while_loading(self, backup):
        command = subprocess.Popen(
            [sys.executable, "-m", "odoo_env.main.production", "restore"], cwd=self.env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONPATH": "src", "ENV_NAME": self.name,
                 "ODOO_VERSION": common.ODOO_VERSION, "ODOO_PORT": self.port,
                 "REPOS_URL": f"file://{self.work}/remotes"})
        command.stdin.write(self.restore(backup, self.name).encode())
        command.stdin.flush()
        limit = time.monotonic() + 120
        while len(self.databases()) < 2 and time.monotonic() < limit:
            time.sleep(0.2)
        self.assertEqual(2, len(self.databases()), "it did not start to load")
        command.send_signal(signal.SIGTERM)
        log = command.communicate(timeout=180)[0].decode()
        self.assertNotEqual(0, command.returncode)
        self.assertIn("Interrupted", log)

    def attach(self, odoo, text):
        content = "raw" if common.ODOO_VERSION == "20.0" else "datas"
        file = odoo("ir.attachment", "create", [{
            "name": "a.txt", "public": True,
            content: base64.b64encode(text.encode()).decode()}])[0]
        self.files[file] = text

    def back_up_while(self, action):
        """Does it when Odoo has copied the attached files and not the database: it reads this
        table in between."""
        database = self.database
        lock = subprocess.Popen(
            ["docker", "exec", "-i", f"{self.name}-db-1", "psql", "-U", "odoo", "-d", database,
             "-At"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        lock.stdin.write(b"BEGIN; LOCK TABLE ir_module_module; SELECT 1;\n")
        lock.stdin.flush()
        while lock.stdout.readline().strip() != b"1":
            self.assertIsNone(lock.poll())
        with ThreadPoolExecutor() as pool:
            backup = pool.submit(self.assert_make, "backup")
            try:
                limit = time.monotonic() + 60
                while self.sql("SELECT count(*) FROM pg_locks WHERE NOT granted") == ["0"]:
                    self.assertLess(time.monotonic(), limit, "it did not start to copy")
                    time.sleep(0.2)
                action()
            finally:
                lock.communicate(b"COMMIT;\n", timeout=30)
            return backup.result().split()[-1]

    def break_data(self, file):
        """Something that PostgreSQL does not accept, in the middle of a file that is whole."""
        with zipfile.ZipFile(file) as archive:
            content = {name: archive.read(name) for name in archive.namelist()}
        before, table, after = content["dump.sql"].partition(b"\nCOPY public.res_lang (")
        self.assertTrue(table)
        content["dump.sql"] = before + table + after.replace(b"\n", b"\nbroken\n", 1)
        with zipfile.ZipFile(file, "w") as archive:
            for name, data in content.items():
                archive.writestr(name, data)

    def test_is_created_saved_and_recovered(self):
        self.assert_fails("There is no production yet", "backup")
        self.assert_fails("There is no production yet", "up")
        log = self.assert_make("init")
        self.password = log.split("Password: ")[1].split()[0]
        self.assert_fails("Production already exists", "init")
        self.assert_make("up")
        self.assertIsNone(self.session("admin"))
        odoo = self.session(self.password)
        self.assertEqual([], odoo("ir.module.module", "search", [["demo", "=", True]]))
        self.install(odoo, "my_module")
        self.assertEqual(0o600, (self.env / ".env").stat().st_mode & 0o777)
        self.assert_is_closed()
        self.files = {}
        self.attach(odoo, "hello")
        odoo("res.company", "write", [1], {"name": "Before"})

        backup = self.back_up_while(lambda: self.attach(odoo, "late"))
        release = json.loads((self.env / "backups" / backup / "release.json").read_text())
        self.assertEqual(["pyfiglet==0.8.post1"], release["libraries"])

        # Time goes on: other data, other code and other libraries
        odoo("res.company", "write", [1], {"name": "After"})
        (self.origin / "my_module/main.py").write_text(CONTROLLER.replace("one", "two"))
        (self.origin / "requirements.txt").write_text("pyfiglet>=1\n")
        commit(self.origin)

        # Someone writes the port over the password
        password = (self.env / ".env").read_text()
        (self.env / ".env").write_text(f"ODOO_PORT={self.port}\n")
        self.assert_fails("DB_PASSWORD is missing", "backup")
        shown = output("docker", "compose", "exec", "db", "printenv", "POSTGRES_PASSWORD",
                       cwd=self.env)
        self.assertEqual((0, password), (shown[0], f"DB_PASSWORD={shown[1]}"))
        (self.env / ".env").write_text(password)

        # Nothing of this touches production
        damaged = self.env / "backups/2020-01-01_000000"
        shutil.copytree(self.env / "backups" / backup, damaged)
        os.truncate(damaged / "data.zip", 100_000)
        self.assert_fails("it is damaged", "restore",
                          text=self.restore(damaged.name, self.name))
        shutil.rmtree(damaged)
        self.assert_fails("Cancelled", "restore", text=self.restore(backup, "other"))
        self.assert_fails("Cancelled", "restore", text="9\n")
        with open(self.env / ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for command in ("backup", "stop", "down"):
                self.assert_fails("Another command is working", command)
        self.interrupt_while_loading(backup)
        self.assert_client_works("After")
        for command in ("stop", "down"):
            self.assert_make(command)
            if command == "down":
                # Someone makes space. What runs is built again as it was, and not with what is new
                self.remove_images()
            self.assert_make("up")
            self.assert_client_works("After")

        # Nor does one that only loads in part, and what was stopped is not started
        self.assert_make("stop")
        broken = self.env / "backups/2020-01-01_000001"
        shutil.copytree(self.env / "backups" / backup, broken)
        self.break_data(broken / "data.zip")
        self.assert_fails("COPY res_lang, line 1", "restore",
                          text=self.restore(broken.name, self.name))
        shutil.rmtree(broken)
        running = output("docker", "ps", "--quiet", "--filter", f"name={self.name}-odoo")
        self.assertEqual((0, ""), running)
        self.assert_make("up")
        self.assert_client_works("After")

        # Without its image, the code is built again as it was
        self.remove_images()
        log = self.assert_make("restore", text=self.restore(backup, self.name))
        self.assert_client_works("Before")
        saved = log.split("is in the backup ")[1].split()[0]

        # The server is lost, and only the backups are left
        backups = self.work / "backups"
        shutil.move(self.env / "backups", backups)
        self.clean()
        shutil.rmtree(self.env)
        self.env = self.new_env(self.name, common.ODOO_VERSION, self.environment)
        shutil.move(backups, self.env / "backups")
        (self.env / "backups").chmod(0o755)
        self.assert_make("restore", text=self.restore(saved))
        self.assertEqual(0o700, (self.env / "backups").stat().st_mode & 0o777)
        self.assert_client_works("After")
        self.assertIn(f"restore backup={saved}", (self.env / "history.log").read_text())

        # The database is lost: what runs cannot be saved nor started, only replaced
        self.sql(f'DROP DATABASE "{self.database}" WITH (FORCE)')
        log = self.assert_make("restore", text=self.restore(saved, f"{self.name}\n{self.name}"))
        self.assertIn("could not be backed up", log)
        self.assert_client_works("After")
