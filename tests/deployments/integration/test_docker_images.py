"""What is asked to Docker to build an image."""

import tempfile
import unittest
from pathlib import Path

import common  # noqa: F401
from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.deployments.domain.release import Release
from odoo_env.modules.deployments.infrastructure.gateways.docker_images import DockerImages

DIGEST = "odoo@sha256:" + "a" * 64
REQUIREMENTS = """--extra-index-url https://packages.example/simple
mine>=1  # from there
other==2 \\
    --hash=sha256:00
-i https://pypi.example/simple
--require-hashes
"""


class TestDockerImages(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.clones = Path(temporary.name)
        self.asked = []
        self.images = DockerImages(self.docker, "client", "19.0", Path("Dockerfile"), self.clones,
                                   ())

    def docker(self, *arguments):
        self.asked.append(" ".join(arguments[:2]))
        return DIGEST if "inspect" in arguments else ""

    def test_starts_from_the_latest_odoo(self):
        release = self.images.build("2027-01-01_010000", Code({}, (), ""))
        self.assertEqual("pull --quiet", self.asked[0])
        self.assertEqual(DIGEST, release.odoo_image)

    def test_builds_again_from_the_same_places(self):
        release = Release("2027-01-01_010000", DIGEST, {}, ("mine==1.5", "other==2"))
        self.images.rebuild(release, Code({}, (), REQUIREMENTS))
        self.assertEqual(
            ["--extra-index-url https://packages.example/simple",
             "-i https://pypi.example/simple", "mine==1.5", "other==2"],
            (self.clones / "requirements.txt").read_text().splitlines())
        self.assertNotIn("pull --quiet", self.asked)
