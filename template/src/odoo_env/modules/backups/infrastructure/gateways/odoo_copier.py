from __future__ import annotations

from pathlib import Path

from odoo_env.modules.backups.application.ports.input.backups import Site
from odoo_env.shared.runner import Runner

# Odoo copies the attached files first and the database later. What someone attaches in between is
# in the database without its file, or with half of it: this adds it to the zip
ADD_FILES = """
import sys, zipfile
from pathlib import Path
data, folder = sys.argv[1], Path(sys.argv[2])
with zipfile.ZipFile(data, "a", zipfile.ZIP_DEFLATED) as archive:
    sizes = {file.filename: file.file_size for file in archive.infolist()}
    for path in folder.rglob("*"):
        name = f"filestore/{path.relative_to(folder).as_posix()}"
        try:
            # Of two with the same name, the last one is the one that is read
            if path.is_file() and sizes.get(name) != path.stat().st_size:
                archive.write(path, name)
        except FileNotFoundError:
            pass  # Odoo deletes the ones that nothing uses
"""
DUMP = """
odoo db dump "$0" /tmp/data.zip >&2 || exit 1
python3 -c "$1" /tmp/data.zip "/var/lib/odoo/filestore/$0" >&2 || exit 1
cat /tmp/data.zip
"""
# Odoo loads the data with a psql that goes on after an error, and then says that it went well.
# This one stops, and keeps the reason. It needs the lines "restrict" of the dump out: Odoo adds
# its own, and psql takes the second one as an error
LOAD = r"""
mkdir /tmp/bin && cat > /tmp/bin/psql <<'END' && chmod +x /tmp/bin/psql || exit 1
#!/bin/sh
for word in "$@"; do
    case "$word" in
        */dump.sql) sed -i -E '/^\\(un)?restrict [A-Za-z0-9]+$/d' "$word" || exit 1 ;;
    esac
done
exec /usr/bin/psql -v ON_ERROR_STOP=1 "$@" 2>> /tmp/errors
END
cat > /tmp/data.zip || exit 1
PATH="/tmp/bin:$PATH" odoo db load --move "$0" /tmp/data.zip && exit
cat /tmp/errors >&2 2> /dev/null
exit 1
"""


class OdooCopier:
    """The own commands of Odoo, that copy the database and the attached files together."""

    def __init__(self, odoo: Runner) -> None:
        self._odoo = odoo

    def dump(self, site: Site, file: Path) -> None:
        with open(file, "wb") as output:
            self._odoo("-c", DUMP, site.database, ADD_FILES, image=site.image, entrypoint="sh",
                       stdout=output)

    def load(self, site: Site, file: Path) -> None:
        # By the input: the user of the container may not be allowed to read the file.
        # --move keeps the identity of the database, because it is the same Odoo
        with open(file, "rb") as data:
            self._odoo("-c", LOAD, site.database, image=site.image, entrypoint="sh", stdin=data)
