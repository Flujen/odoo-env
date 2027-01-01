"""Prepares the modules of repos.txt for Docker Compose.

A repository cloned next to this folder is used as it is, in the branch it has. The rest
are cloned in repos/, in the branch 19.0, and updated each time. Then it writes
compose.override.yaml and requirements.txt. Needs git.

Usage: python3 repos.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ODOO_VERSION = "19.0"
ROOT = Path(__file__).resolve().parent
REPOS_URL = os.environ.get("REPOS_URL", "https://github.com")
HEADER = "# Written by repos.py: do not edit.\n"


def read_repos(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    repos = [line.split()[0] for line in lines if line.strip()]
    return [repo for repo in repos if not repo.startswith("#")]


def git(*arguments: str) -> None:
    if subprocess.run(["git", *arguments]).returncode:
        sys.exit(f"ERROR: git {' '.join(arguments)}")


def find_folder(repo: str) -> Path:
    name = repo.split("/")[1]
    sibling = ROOT.parent / name
    if sibling.is_dir():
        return sibling
    clone = ROOT / "repos" / name
    if clone.is_dir():
        git("-C", str(clone), "pull", "--quiet", "--ff-only")
    else:
        git("clone", "--quiet", "--branch", ODOO_VERSION, f"{REPOS_URL}/{repo}.git", str(clone))
    return clone


def find_repos() -> dict[str, Path]:
    """The folder of each repository of repos.txt, and of their own repos.txt."""
    queue = read_repos(ROOT / "repos.txt")
    folders: dict[str, Path] = {}
    for repo in queue:
        if repo in folders:
            continue
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            sys.exit(f"ERROR: repos.txt: write owner/name, not {repo}")
        for other in folders:
            if other.split("/")[1] == repo.split("/")[1]:
                sys.exit(f"ERROR: {other} and {repo} would use the same folder.")
        folders[repo] = find_folder(repo)
        queue += read_repos(folders[repo] / "repos.txt")
    return folders


def main() -> None:
    volumes = []
    # The folder of the image, empty: without repositories Odoo needs one all the same
    addons = ["/mnt/extra-addons"]
    requirements = []
    for repo, folder in find_repos().items():
        path = os.path.relpath(folder, ROOT)
        print(f"{repo}: {path}")
        if (folder / "requirements.txt").exists():
            requirements.append((folder / "requirements.txt").read_text(encoding="utf-8"))
        # Odoo does not start with a folder that has no modules
        if not any(folder.glob("*/__manifest__.py")):
            print("  It has no modules yet: left out.")
            continue
        addons.append(f"/mnt/repos/{folder.name}")
        volumes.append(f'      - "./{path}:{addons[-1]}:ro"\n')
    if volumes:
        volumes.insert(0, "    volumes:\n")
    (ROOT / "requirements.txt").write_text(HEADER + "\n".join(requirements), encoding="utf-8")
    (ROOT / "compose.override.yaml").write_text(
        f"""{HEADER}services:
  odoo:
    configs:
      - source: odoo
        target: /etc/odoo/odoo.conf
{"".join(volumes)}
configs:
  odoo:
    content: |
      [options]
      addons_path = {",".join(addons)}
      data_dir = /var/lib/odoo
      db_name = odoo
      http_interface = 0.0.0.0
      with_demo = True
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
