#!/usr/bin/env python3
"""Runs the tests. Needs copier, git and, with a version, Docker.

Usage: tests/run.py          everything that does not run Odoo, in seconds
       tests/run.py 19.0     the commands of an environment, with that Odoo
"""

import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def load(folder):
    return unittest.TestLoader().discover(str(folder), top_level_dir=str(folder))


if __name__ == "__main__":
    import common

    if len(sys.argv) > 1:
        common.ODOO_VERSION = sys.argv[1]
        folders = [TESTS / "e2e"]
    else:
        folders = [TESTS, *sorted(TESTS.glob("*/unit")), *sorted(TESTS.glob("*/integration"))]
    suite = unittest.TestSuite(load(folder) for folder in folders)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
