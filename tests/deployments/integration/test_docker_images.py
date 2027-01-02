"""What is asked to Docker to build an image."""

import tempfile
import unittest
from pathlib import Path

import common  # noqa: F401
from odoo_env.modules.deployments.application.ports.output.code import Code
from odoo_env.modules.deployments.domain.release import Release
from odoo_env.modules.deployments.infrastructure.gateways.docker_images import DockerImages
from odoo_env.shared.failure import Failure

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
        self.frozen = ""
        self.images = DockerImages(self.docker, "client", "19.0", Path("Dockerfile"), self.clones,
                                   ())

    def docker(self, *arguments):
        self.asked.append(" ".join(arguments[:2]))
        if "freeze" in arguments:
            return "" if DIGEST in arguments else self.frozen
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

    def test_only_installs_from_the_addresses_of_the_code(self):
        code = Code({}, (), "one @ https://token@host/one.whl ; python_version > '3'\n"
                            "git+https://host/two.git@main#egg=two\n")
        # As pip writes them
        good = ("one @ https://host/one.whl#sha256=00", "three==3",
                f"two @ git+https://host/two.git@{'1' * 40}")
        self.frozen = "\n".join(good)
        release = self.images.build("2027-01-01_010000", code)
        self.assertEqual(good, release.libraries)
        self.images.rebuild(release, code)

        for bad in ("one @ https://evil/one.whl", "one @ https://host/other.whl",
                    "one @ https://host@evil/one.whl", "one @ http://host/one.whl",
                    "two @ git+https://host/evil.git@main", "one @ file:///one.whl"):
            self.asked.clear()
            with self.subTest(bad), self.assertRaises(Failure):
                self.images.rebuild(Release(release.id, DIGEST, {}, (bad,)), code)
            self.assertEqual([], self.asked)
