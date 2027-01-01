# my-env

Odoo 19.0 for development, with the modules of the repositories in `repos.txt`.
The passwords are not secret and the data can be deleted: never use it in a server.

## Start

Needs Docker, git and Python 3.9 or later.

1. Write in `repos.txt` the repositories whose modules you need, as `owner/name`. The ones
   they need are added on their own.
2. Prepare the modules:

   ```bash
   python3 repos.py
   ```

3. Create the database with the modules you want, separated by commas, and demo data:

   ```bash
   docker compose run --rm odoo odoo -i my_module --stop-after-init
   ```

4. Start Odoo:

   ```bash
   docker compose up -d
   ```

Open <http://localhost:8069> and enter as `admin`, password `admin`. If that port is in use,
write another one in a file named `.env`: `ODOO_PORT=8070`.

## Where the code is

- **Next to this folder:** a repository cloned there, with the same name, is used as it is, in
  the branch it has. Clone there the ones you work on.
- **In `repos/`:** the rest. `repos.py` clones them in the branch `19.0` and
  updates them each time. A private one needs your git to have access to it.

Run `python3 repos.py` again, and then `docker compose up -d --build`, when `repos.txt` or the
Python libraries of a module change, or to bring what is new in `repos/`.

A package of the system that a module needs goes in the `Dockerfile`.

## Work

Changes in Python and XML are seen without restarting. New fields and data need the module to
be updated:

```bash
docker compose run --rm odoo odoo -u my_module --stop-after-init
```

| To                                    | Run                                                     |
| ------------------------------------- | ------------------------------------------------------- |
| See the log                           | `docker compose logs -f odoo`                           |
| Open a Python console with the data   | `docker compose run --rm odoo odoo shell`               |
| Open the database                     | `docker compose exec db psql -U odoo odoo`              |
| Stop                                  | `docker compose down`                                   |
| **Delete the data** and start again   | `docker compose down -v`                                |

The tests of a repository are run from it, with its `.github/test.py`: this environment is to
try the modules by hand.

## Update from the template

With your changes committed:

```bash
copier update
```

Changing the version of Odoo needs the data deleted, and the repositories next to this folder
in the branch of that version.
