# Changelog

Versions follow [SemVer](https://semver.org/). A published tag never moves.

## v0.2.0 - 01-02-2027

- A new question chooses the environment: `development` or `production`. Each one gets its own
  files and commands. One made with v0.1.0 is of development.
- Both use `make`: `init`, `up`, `stop`, `down` and `logs`, also of only `odoo` or `db`. Modules
  are installed and updated from Apps.
- Production: `make backup` saves its data with the code that runs, and `make restore` lists the
  backups and goes back to both. If something fails, production goes on as it was. It is not ready
  for a client: it has no public address, daily backup nor command to bring new code.
- In both, new databases have no demo data, the manager of databases of Odoo is disabled and the
  logs have a limit.
- `repos.py` is replaced by `make init`. After `copier update`, run it once: it keeps the
  database and the clones of `repos/`.

## v0.1.0 - 01-01-2027

- First version, only for development: Odoo 18.0, 19.0 or 20.0 and PostgreSQL with Docker
  Compose. It asks for the name and the Odoo version.
- `repos.py` uses the repositories of `repos.txt` cloned next to the environment, and clones the
  rest, with the ones they need.
