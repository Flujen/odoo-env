"""A server in memory. Each step can be told to fail."""

import common  # noqa: F401
from odoo_env.modules.deployments.application.interactors.initialize import Initialize
from odoo_env.modules.deployments.application.interactors.restore import Restore
from odoo_env.modules.deployments.application.interactors.start import Start
from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.deployments.domain.release import Production, Release
from odoo_env.shared.failure import Failure

OLD = Release("2027-01-01_010000", "odoo@sha256:" + "a" * 64, {"Flujen/mine": "1" * 40}, ())
NOW = Release("2027-01-02_010000", "odoo@sha256:" + "b" * 64, {"Flujen/mine": "2" * 40}, ())
CURRENT = Production(NOW, "odoo_now")


def refuse(log):
    raise Failure("CANCELLED")


class Server:
    def __init__(self, current=None, fail=None):
        self.fail = dict(fail or {})
        self.current_production = current
        self.running = current.database if current else None
        self.databases = {current.database} if current else set()
        self.images = {NOW.id}
        self.saved = []
        self.history = []
        self.fetched = None
        self.started = []

    def _step(self, name):
        if name in self.fail:
            raise self.fail.pop(name)

    def initialize(self):
        return Initialize(self, self, self, State(self), self, self,
                       lambda: "2027-01-03_010000")

    def start_command(self):
        return Start(self, self, self, State(self), self)

    def restore(self):
        return Restore(Backups(self), self, self, self, self, State(self), self, self,
                       lambda: "2027-01-03_010000")

    def step(self, code):
        pass

    def add(self, action, production, backup_id=""):
        self.history.append((action, production.release.id, backup_id))

    def fetch(self, commits=None):
        self._step("fetch")
        self.fetched = commits
        return Code(commits or {"Flujen/mine": "3" * 40}, ("mine",), "")

    def build(self, release_id, code):
        self._step("build")
        self.images.add(release_id)
        return Release(release_id, OLD.odoo_image, code.commits, ())

    def exists(self, release):
        return release.id in self.images

    def rebuild(self, release, code):
        self._step("build")
        self.images.add(release.id)

    def create(self, production, admin_password):
        self.databases.add(production.database)
        self._step("create")

    def drop(self, production):
        assert self.running != production.database
        self._step("drop")
        self.databases.discard(production.database)

    def start(self, production):
        assert production.database in self.databases
        self.running = production.database
        self.started.append(production.database)
        self._step("start")

    def stop(self):
        self.running = None
        self._step("stop")

    def is_running(self):
        return self.running is not None


class State:
    def __init__(self, server):
        self.server = server

    def current(self):
        return self.server.current_production

    def set(self, production):
        self.server.current_production = production


class Backups:
    def __init__(self, server):
        self.server = server

    def release(self, backup_id):
        self.server._step("check")
        return OLD

    def create(self, production):
        assert self.server.running is None, "someone could write data that would be lost"
        self.server._step("save")
        self.server.saved.append(production.database)
        return "2027-01-03_010001"

    def load(self, backup_id, production):
        self.server.databases.add(production.database)
        self.server._step("load")
