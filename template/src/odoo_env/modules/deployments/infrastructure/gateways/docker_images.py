from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlsplit

from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.deployments.domain.release import Release
from odoo_env.modules.deployments.infrastructure.gateways.release_data import image_name
from odoo_env.shared.failure import Failure
from odoo_env.shared.runner import Runner

# The lines of a requirements.txt that say where the libraries are, and not which ones
PLACES = re.compile(r"\s*(-i|-f|--index-url|--extra-index-url|--find-links|--trusted-host)\b")
ADDRESS = re.compile(r"[a-z+]+://\S+")


class DockerImages:
    """An image for each release, with Odoo, the libraries and the code inside."""

    def __init__(self, docker: Runner, name: str, odoo_version: str, dockerfile: Path,
                 clones: Path, options: tuple[str, ...]) -> None:
        self._docker = docker
        self._name = name
        self._odoo_image = f"odoo:{odoo_version}"
        self._dockerfile = dockerfile
        self._clones = clones
        self._options = options

    def build(self, release_id: str, code: Code) -> Release:
        base = self._pinned_odoo()
        image = f"{self._name}:{release_id}"
        self._build(image, base, code.addons, code.requirements)
        # Only what the image adds: the versions that Odoo brings come with it
        own = set(self._libraries(base))
        libraries = tuple(line for line in self._libraries(image) if line not in own)
        # Now, and not the day that a backup is needed
        check_addresses(libraries, code.requirements)
        return Release(release_id, base, code.commits, libraries)

    def exists(self, release: Release) -> bool:
        try:
            self._docker("image", "inspect", image_name(self._name, release))
            return True
        except Failure:
            return False

    def rebuild(self, release: Release, code: Code) -> None:
        check_addresses(release.libraries, code.requirements)
        places = filter(PLACES.match, code.requirements.splitlines())
        self._build(image_name(self._name, release), release.odoo_image, code.addons,
                    "\n".join([*places, *release.libraries]))

    def _pinned_odoo(self) -> str:
        """The image by its content: its name is of a different Odoo each week. The one in the
        server may be old, without the fixes of security."""
        self._docker("pull", "--quiet", self._odoo_image)
        return self._docker("image", "inspect", "--format", "{{index .RepoDigests 0}}",
                            self._odoo_image).strip()

    def _build(self, image: str, base: str, addons: tuple[str, ...], requirements: str) -> None:
        self._clones.mkdir(parents=True, exist_ok=True)
        folders = ",".join(["/mnt/extra-addons", *(f"/mnt/repos/{name}" for name in addons)])
        options = "\n".join(self._options)
        self._write("requirements.txt", requirements)
        self._write("odoo.conf", f"[options]\naddons_path = {folders}\n"
                                 f"data_dir = /var/lib/odoo\n{options}")
        # Only the code of this release: a repository may not be in the list anymore
        self._write(".dockerignore", "\n".join([
            "*", "!requirements.txt", "!odoo.conf", *(f"!{name}" for name in addons),
            "**/.git"]))
        self._docker("build", "--quiet", "--tag", image,
                     "--build-arg", f"ODOO_IMAGE={base}", "--file", str(self._dockerfile),
                     str(self._clones))

    def _write(self, name: str, text: str) -> None:
        (self._clones / name).write_text(text + "\n", encoding="utf-8")

    def _libraries(self, image: str) -> list[str]:
        return self._docker("run", "--rm", "--entrypoint", "pip3", image,
                            "freeze").splitlines()


def check_addresses(libraries: tuple[str, ...], requirements: str) -> None:
    """The release may come from a backup that someone changed: it cannot bring a library from an
    address that the code does not ask for."""
    known = {place(address) for address in ADDRESS.findall(requirements)}
    for library in libraries:
        address = library.partition(" @ ")[2]
        if address and place(address) not in known:
            raise Failure("UNKNOWN_LIBRARY", library=library)


def place(address: str) -> tuple[str, ...]:
    """Without what pip removes or adds: the user, the commit of git and the hash."""
    parts = urlsplit(address)
    path = parts.path
    if "+" in parts.scheme:
        path = path.rpartition("@")[0] or path
    return parts.scheme, parts.netloc.rpartition("@")[2], path, parts.query
