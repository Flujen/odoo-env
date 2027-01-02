# Architecture

What a Flujen environment is, how the template makes it and why. To use it, read the
[README](README.md); to change it, [CONTRIBUTING](CONTRIBUTING.md).

## Purpose

Own everything that runs: a repository of modules says what it needs, and the environment
decides where it comes from and runs it.

It aims to be practical, quick and flexible rather than to fit every case: few commands, and
the tools of Docker and Odoo before own ones.

It does not create modules ([odoo-module](https://github.com/Flujen/odoo-module)) nor check
them ([odoo-repo](https://github.com/Flujen/odoo-repo)).

| Environment | Code                                | Data                      | State    |
| ----------- | ----------------------------------- | ------------------------- | -------- |
| Development | Your clones, in any branch          | Can be deleted            | Done     |
| Production  | The latest of the branch of each repository, inside the image | Real | Created, saved and recovered. Not ready for a client |
| Staging     | One branch of each repository       | Neutralized copy of production | Not done. It will be an addition to production |

Development and production are separate copies: a question of Copier chooses which one, and each
one only has its own files and commands.

## Policies

| Policy                                                 | How                                             |
| ------------------------------------------------------ | ----------------------------------------------- |
| The environment owns Docker, not the module repositories | They bring no file for it                     |
| One list says which repositories run                   | `repos.txt`, and the ones they list             |
| The environment does not change the code               | It is mounted read-only, or inside the image    |
| A backup is the data and its code                      | The commits, the exact Odoo and the libraries go with it |
| Nothing overwrites the database in use                 | Creating production or restoring uses a new one          |
| What fails leaves production as it was                 | Each step is undone, also when it is interrupted |
| Nothing is reachable from other computers              | The ports are only open in `127.0.0.1`          |
| No secret is committed                                 | `.env` is ignored. Development has no secrets   |
| Modules are installed and updated from Odoo            | There is no command for it: Apps does it         |
| The environment runs the official image of Odoo        | The `Dockerfile` starts from it                 |

## Map

| Path                     | What it holds                                                     |
| ------------------------ | ----------------------------------------------------------------- |
| `copier.yml`             | The questions, and the files that each environment does not get   |
| `template/`              | The files of an environment. Only the ones in `.jinja` are rendered |
| `template/src/odoo_env/` | What the commands do                                              |
| `tests/<module>/`        | Tests of each module, without Odoo                                |
| `tests/e2e/`             | The commands, with a real Odoo                                    |
| `tests/test_template.py` | What is generated and its update                                  |
| `tests/test_architecture.py` | That the code keeps the order below                           |

## The code

It follows Clean Architecture: a folder for each subject and, inside, the same three layers.

```
src/odoo_env/
├── modules/
│   ├── repositories/     finds the code of the modules
│   ├── backups/          writes, checks and reads the backups
│   └── deployments/      creates, starts, backs up and restores production
│       ├── domain/           what a release is
│       ├── application/      the order of the steps, and how to go back
│       │   ├── ports/            what it needs, without saying who does it
│       │   └── interactors/      one file for each command
│       └── infrastructure/   how each step is done, and what the person reads
├── shared/               errors and interruptions
├── platform/             runs docker, git and odoo
└── main/                 reads the configuration and joins everything
    ├── development/          the command of development
    └── production/           the commands of production
```

- A layer only uses the ones above it in that list: the decisions do not know Docker.
- `deployments` uses the other two through their `ports/input`, and they do not know it. That is
  why restoring is there: it changes the data and the code.
- Development only gets `repositories`. What only one of them uses in there has its name:
  `development_*` and `server_*`. `_exclude`, in `copier.yml`, leaves out the rest.
- Only `main` reads the environment and `.env`. The `Makefile` gives it the name and the version,
  so no file in `src/` is rendered by Copier and the tests use them directly.

## How development works

1. `make init` reads `repos.txt` and the `repos.txt` of each repository. It uses the clone next
   to the environment, or makes one in `repos/`.
2. It writes two files that are not committed: `requirements.txt`, with the Python libraries of
   all of them, and `compose.override.yaml`, with their folders and the configuration of Odoo.
3. Docker Compose joins that file with `compose.yaml` on its own. With both, it builds the image
   and creates the database, only if there is none.

`make up`, `stop`, `down` and `logs` only call Docker Compose.

## How production works

**Init:** downloads the latest code and the latest Odoo of its version, builds an image with them
and creates a database, with a random password for `admin`. It does not start it.

**Up:** starts that image with that database, and waits until the page to enter opens. If the image
is not in the server, it is built again from the release, as a restore does.

**Stop and down:** the ones of Docker Compose, but they wait for no other command to be working.

**Backup:** Odoo writes its database and files in a zip, without stopping. The files that someone
attached meanwhile are added. It is read whole and written to the disk, and only then it is a
backup. `release.json` goes with it. Only the user that runs the commands can open `backups/`.

**Restore:**

1. Checks the backup, and builds its image again if it is not in the server: the same commits,
   Odoo and versions of the libraries.
2. Loads it in a new database while production goes on. The first error of PostgreSQL stops it.
3. Stops Odoo, saves what there was, and starts with the new database. If it cannot be saved, it
   asks before going on, and the old database stays in the server.
4. If it does not open, goes back to the one before, and starts it if it was running. If it does,
   deletes the old database, when it is already in a backup.

`production.json` says which release and which database are in use.

**If someone gets into Odoo:** its user of PostgreSQL only has its own databases, and it runs only
the code of its image: it cannot write in any folder where Odoo or Python look for code.

## Decisions

| Decision                                    | Why                                                              |
| ------------------------------------------- | ---------------------------------------------------------------- |
| The clones you work on are out of the environment | One clone serves for developing and for several environments |
| Only the repositories of the list are mounted | The folder that holds them may have others, with private files |
| Two separate copies, and not one for both  | They run in different places and are configured differently. Nobody can run by mistake the command of the other |
| `up`, `stop` and `down` do the same as in Docker | They are known. What prepares or downloads is only in `init` |
| `make` for the commands and Python for what they do | `make` is short and known. Going back when something fails needs tests |
| Clean Architecture, with more files        | The folder says the subject and the layer, and each failure is tested without Docker |
| Own commands and not `odooctl`             | In our test a failed deploy left production down                 |
| The page to enter says if Odoo works       | `/web/health` answers even when no page opens                    |
| A backup adds the files that Odoo left out | Odoo copies them before the database: what is attached in between would be lost, and stopping it for each backup is worse |
| The `psql` that loads a backup is an own one | The one that Odoo calls goes on after an error, and Odoo says that it went well |
| Odoo has its own user of PostgreSQL        | With the one that the image creates, a module with an injection of SQL runs commands in the server of PostgreSQL |
| A library from an address must be in the `requirements.txt` of the code | The release of a backup may have been changed, and installing a library runs its code |
| Odoo is fixed by the content of its image  | `odoo:19.0` is a different one each week                          |
| The configuration is written by a command  | The folders change with each environment, and 18.0 does not accept `*` in their path |
| The libraries are in the image              | They are installed once, not each time it starts                 |
| PostgreSQL 17                               | The one that `odoo-repo` tests with                              |

## Known limits

- The libraries of all the repositories are installed together: two that ask for incompatible
  versions stop the build.
- Two repositories with the same name and different owner cannot be used together.
- It does not check the branch of a clone that is next to the environment.
- The repositories in `repos/` are at the end of their branch, so two people may have different
  code.
- A release keeps the commits, the Odoo and the Python libraries, but not the packages of the
  system added to the `Dockerfile`: the ones of today are used.
- If the server turns off in the seconds in which a restore changes the database, Odoo may stay
  stopped: `make up` starts it, and no data is lost.
- Nothing checks the free space before restoring.
- Backups are not signed: restore only the ones that you trust. One that someone changed can bring
  other data and the code of another repository.
- A production created with v0.2.0 keeps its user of PostgreSQL, that can do it all, and its image,
  where Odoo can change the code. To change them, restore a backup in a new installation.
- Two environments with the same name in one computer would share their data.
- There is no command to bring new code to production.
- A package or a repository added in development has to be added in production too.
- No mail server: Odoo cannot send mail.
