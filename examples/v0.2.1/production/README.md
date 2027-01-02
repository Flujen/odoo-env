# production

Odoo 19.0 in production, with the modules of the repositories in `repos.txt`.
`make` alone lists the commands.

**Not ready for a client:** it can be created, saved and recovered, but it has no public address,
no daily backup, no copy outside the server and no command to bring new code.

Needs Docker, git, make and Python 3.9 or later.

## Create it

In the server, with this folder cloned there:

1. Write in `repos.txt` the repositories whose modules it needs, as `owner/name`. The ones they
   need are added on their own. The git of the server needs access to the private ones.
2. Create it. It shows the password of `admin` only once:

   ```bash
   make init
   ```

3. Start it:

   ```bash
   make up
   ```

It is at <http://localhost:8069>, only reachable from the server. To use another port, add the
line `ODOO_PORT=8070` to the file `.env`, and keep the ones it has: one is the password of the
database. The modules are installed from Apps, in Odoo.

The code is the latest of the branch `19.0` of each repository on the day of
`make init`, and it is inside the image: changing a file in the server changes nothing. A package
of the system that a module needs goes in the `Dockerfile`, before `make init`.

## Use it

| To                                     | Run                                  |
| -------------------------------------- | ------------------------------------ |
| Start it                               | `make up`                            |
| Stop it: **nobody can use it**         | `make stop`                          |
| Also remove its containers             | `make down`                          |
| See the log                            | `make logs`                          |
| See only one                           | `make logs odoo` or `make logs db`   |
| Save the data and the code that runs   | `make backup`                        |
| Choose a backup and go back to it      | `make restore`                       |

- **It starts on its own** when the server does, unless it was stopped.
- **Restoring brings back the data and also the code** of that moment, and leaves it started.
  First it saves what there was, and if something fails production goes on as it was, also if it
  was stopped. If it cannot be saved, it asks before going on. It needs free space for another
  copy of the data.
- **In a new server**, copy the folder of a backup to `backups/` and restore it, without
  `make init`.
- **Backups are not deleted on their own:** delete the folders you do not need.
- **Never run `docker compose down -v`:** it deletes the data.

These files are only in the server, and git ignores them: `.env` has the password of the
database, `production.json` says what is running, `backups/` has the data of the client and
`history.log` who did what. Do not delete the first two.

## Update from the template

With your changes committed:

```bash
copier update
```

Keep the version of Odoo and the kind of environment: neither can be changed here.
