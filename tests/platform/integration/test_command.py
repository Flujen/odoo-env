"""Ctrl-C in a terminal, that reaches the command and also the tool that it runs."""

import os
import subprocess
import sys
import unittest

from common import TEMPLATE

# Like Docker, the tool listens to Ctrl-C even if it starts with it ignored
TOOL = """
import signal, time
signal.signal(signal.SIGINT, signal.SIG_DFL)
time.sleep(1)
print("finished")
"""
COMMAND = f"""
import os, signal, sys, threading
from pathlib import Path
from odoo_env.platform.command import Command
from odoo_env.shared.interruptions import uninterrupted
threading.Timer(0.5, os.killpg, (0, signal.SIGINT)).start()
with uninterrupted():
    print(Command(sys.executable, cwd=Path.cwd())("-c", {TOOL!r}))
"""


class TestCommand(unittest.TestCase):
    def test_what_must_not_be_interrupted_goes_on(self):
        result = subprocess.run(
            [sys.executable, "-c", COMMAND], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", start_new_session=True, timeout=30,
            env={**os.environ, "PYTHONPATH": str(TEMPLATE / "template/src"),
                 "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual((0, "finished"), (result.returncode, result.stdout.strip()))
