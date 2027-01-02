from __future__ import annotations

import http.client
import http.cookiejar
import time
import urllib.request

from odoo_env.modules.deployments.domain.release import Production
from odoo_env.modules.deployments.infrastructure.gateways.release_data import image_name
from odoo_env.shared.failure import Failure
from odoo_env.shared.runner import Runner


class ComposeSite:
    def __init__(self, compose: Runner, name: str, url: str, wait: float) -> None:
        self._compose = compose
        self._name = name
        self._url = url
        self._wait = wait

    def start(self, production: Production) -> None:
        self._compose("up", "--detach", "odoo", env={
            "ODOO_IMAGE": image_name(self._name, production.release),
            "ODOO_DATABASE": production.database})
        # /web/health answers even when Odoo cannot show a page
        limit = time.monotonic() + self._wait
        while not self._shows_login():
            if time.monotonic() > limit:
                raise Failure("SITE_NOT_OPEN", log=self._compose("logs", "--tail", "60", "odoo"))
            time.sleep(1)

    def stop(self) -> None:
        self._compose("stop", "odoo")

    def is_running(self) -> bool:
        # One that fails and starts again all the time is also meant to be running
        return bool(self._compose("ps", "--status", "running", "--status", "restarting",
                                  "--quiet", "odoo").strip())

    def _shows_login(self) -> bool:
        # Odoo redirects forever without cookies
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        try:
            with opener.open(f"{self._url}/web/login", timeout=30) as response:
                return b'name="password"' in response.read()
        except (OSError, http.client.HTTPException):
            return False
