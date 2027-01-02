# development

Odoo 19.0 for development, with the modules of the repositories in `repos.txt`.
`make` alone lists the commands. The passwords are not secret and the data can be deleted.

Needs Docker, git, make and Python 3.9 or later.

## Start

1. Write in `repos.txt` the repositories whose modules you need, as `owner/name`. The ones they
   need are added on their own.
2. Prepare it. It brings the code, builds the image and creates the database, without demo data:

   ```bash
   make init
   ```

3. Start it:

   ```bash
   make up
   ```

Open <http://localhost:8069> and enter as `admin`, password `admin`. If that port is in use,
write another one in a file named `.env`: `ODOO_PORT=8070`. The modules are installed from Apps.

## Where the code is

- **Next to this folder:** a repository cloned there, with the same name, is used as it is, in
  the branch it has. Clone there the ones you work on.
- **In `repos/`:** the rest, cloned in the branch `19.0`. A private one needs your
  git to have access to it.

Run `make init` and `make up` again when `repos.txt`, the `Dockerfile` or the Python libraries of
a module change, or to bring what is new in `repos/`. It does not touch the database.

A package of the system that a module needs goes in the `Dockerfile`.

## Work

Changes in Python and XML are seen without restarting. New fields and data need the module to be
updated, from Apps. For Apps to show a module you have just written, use *Update Apps List* there,
in the developer mode of Odoo.

| To                                    | Run                                                     |
| ------------------------------------- | ------------------------------------------------------- |
| Start it                              | `make up`                                               |
| Stop it                               | `make stop`                                             |
| Also remove its containers            | `make down`                                             |
| See the log                           | `make logs`                                             |
| See only one                          | `make logs odoo` or `make logs db`                      |
| Update a module when Odoo does not let you enter | `docker compose run --rm odoo odoo -u my_module --stop-after-init` |
| Open a Python console with the data   | `docker compose run --rm odoo odoo shell`               |
| Open the database                     | `docker compose exec db psql -U odoo odoo`              |
| **Delete the data**, to start again with `make init` | `docker compose down -v`                 |

A new field in users or contacts is the usual case of the one that does not let you enter.

The tests of a repository are run from it, with its `.github/test.py`: this environment is to try
the modules by hand.

## Update from the template

With your changes committed:

```bash
copier update
```

Then run `make init`. Keep the kind of environment: production is another copy. Changing the
version of Odoo needs the data deleted, and the repositories next to this folder in the branch of
that version.
