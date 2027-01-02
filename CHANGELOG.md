# Changelog

Versions follow [SemVer](https://semver.org/). A published tag never moves.

## v0.2.1 - 01-02-2027

Fixes of production. Nothing new in development. After `copier update`, run `make up`, and then
`make backup`: the backups made before may lack files.

Fixes of `make restore`:

- A backup that loads only in part is not accepted. Before, the restore could end well with data
  missing.
- It works when what runs now is broken: it asks before going on without saving it, instead of
  trying to start it again first.
- Going back after a failure is not interrupted, not even with Ctrl-C.
- If it fails, production is only started again if it was running.

Fixes of `make backup`:

- It has the files that someone attaches while it is being made. Before, they could be missing.
- A backup is on the disk before the restore deletes what it replaces, also if the power goes out.
- `backups/` is closed to the other users of the server also when it was made by hand.

Fixes of `make init` and `make up`:

- If `.env` loses the password of the database, the commands stop and say how to recover it. Before,
  they invented another one and Odoo could not open its database.
- `make up` builds again the image of production if it was deleted, for example to make space.
- An image is built again with the same indexes of libraries of `requirements.txt`, also private
  ones.
- Production is created with the latest Odoo of its version, not with an old one that the server
  had. It needs internet, as it already did for the code.
- If `history.log` cannot be written, it is a warning. Before, the password of `admin` was lost.

Security of production:

**A production created with v0.2.0 goes on working, but the first two need a new installation:**
create another environment, copy a backup to its `backups/` and restore it.

- Odoo enters PostgreSQL with a user that cannot run commands in its server.
- Odoo cannot change its own code, nor leave other code that runs after a restart.
- An image that is built again only takes libraries from an address if the `requirements.txt` of
  its repositories has it. Before, a backup that someone changed could bring any.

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
