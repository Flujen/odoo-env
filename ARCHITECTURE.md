# Architecture

What a Flujen environment is, how the template makes it and why. To use it, read the
[README](README.md); to change it, [CONTRIBUTING](CONTRIBUTING.md).

## Purpose

Own everything that runs: a repository of modules says what it needs, and the environment
decides where it comes from and runs it.

It aims to be practical, quick and flexible rather than to fit every case: few files, and
Docker Compose before own commands.

It does not create modules ([odoo-module](https://github.com/Flujen/odoo-module)) nor check
them ([odoo-repo](https://github.com/Flujen/odoo-repo)).

| Environment | Code                                | Data                      | State    |
| ----------- | ----------------------------------- | ------------------------- | -------- |
| Development | Your clones, in any branch          | Demo, and can be deleted  | Done     |
| Staging     | One branch of each repository       | Neutralized copy of the real ones | Not done |
| Production  | Each repository fixed to a commit   | Real                      | Not done |

## Policies

| Policy                                                 | How                                             |
| ------------------------------------------------------ | ----------------------------------------------- |
| The environment owns Docker, not the module repositories | They bring no file for it                     |
| One list says which repositories run                   | `repos.txt`, and the ones they list             |
| The environment does not change the code               | It is mounted read-only                         |
| Development is not reachable from other computers      | The port is only open in `127.0.0.1`            |
| No secret is committed                                 | `.env` is ignored, and development has none     |
| The environment runs the official image of Odoo        | The `Dockerfile` starts from it                 |

## Map

| Path                     | What it holds                                                     |
| ------------------------ | ----------------------------------------------------------------- |
| `copier.yml`             | The questions: name and Odoo version                              |
| `template/`              | The files of an environment. Only the ones in `.jinja` are rendered |
| `tests/test_template.py` | Tests of what it generates, `repos.py` and the update, without Docker |
| `tests/test_odoo.py`     | Starts an environment and works in it                             |
| `tests/common.py`        | What both use                                                     |

## How it works

1. `repos.py` reads `repos.txt` and the `repos.txt` of each repository. It uses the clone next
   to the environment, or makes one in `repos/`.
2. It writes two files that are not committed: `requirements.txt`, with the Python libraries of
   all of them, and `compose.override.yaml`, with their folders and the configuration of Odoo.
3. Docker Compose joins that file with `compose.yaml` on its own, builds the image and starts.

## Decisions

| Decision                                    | Why                                                              |
| ------------------------------------------- | ---------------------------------------------------------------- |
| The clones you work on are out of the environment | One clone serves for developing and for several environments |
| Only the repositories of the list are mounted | The folder that holds them may have others, with private files |
| Plain `docker compose`, without own commands | Nothing to learn nor maintain                                   |
| `repos.py` writes the configuration         | The folders change with each environment, and 18.0 does not accept `*` in their path |
| The libraries are in the image              | They are installed once, not each time it starts                 |
| PostgreSQL 17                               | The one that `odoo-repo` tests with                              |

## Known limits

- The libraries of all the repositories are installed together: two that ask for incompatible
  versions stop the build.
- Two repositories with the same name and different owner cannot be used together.
- It does not check the branch of a clone that is next to the environment.
- The repositories in `repos/` are at the end of their branch, so two people may have different
  code.
- No mail server: Odoo cannot send mail.
