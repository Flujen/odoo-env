"""The code of an environment keeps the order that ARCHITECTURE.md describes."""

import ast
import re
import unittest

from common import TEMPLATE

CODE = TEMPLATE / "template/src"
# What each layer may use, besides itself and shared
INNER = {"domain": (), "application": ("domain",), "infrastructure": ("domain", "application")}


def imports(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom):
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (name.name for name in node.names)


def allowed(path, imported):
    if not imported.startswith("odoo_env.") or imported.startswith("odoo_env.shared."):
        return True
    place = path.relative_to(CODE / "odoo_env").parts
    if place[0] == "main":
        return True
    if place[0] != "modules":
        return imported.startswith(f"odoo_env.{place[0]}.")
    _, module, layer = place[:3]
    found = re.match(r"odoo_env\.modules\.(\w+)\.(\w+)", imported)
    if not found:
        return False
    if found[1] == module:
        return found[2] in (layer, *INNER[layer])
    # Another module: only from the outside, and only what it offers
    return (module == "deployments" and layer == "infrastructure"
            and imported.startswith(f"odoo_env.modules.{found[1]}.application.ports.input."))


class TestArchitecture(unittest.TestCase):
    def test_the_decisions_do_not_depend_on_the_tools(self):
        files = list(CODE.rglob("*.py"))
        self.assertTrue(files)
        wrong = [f"{path.relative_to(CODE)} uses {name}"
                 for path in files for name in imports(path) if not allowed(path, name)]
        self.assertEqual([], wrong)
