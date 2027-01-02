# odoo-env

[![CI](https://github.com/Flujen/odoo-env/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Flujen/odoo-env/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Flujen/odoo-env)](https://github.com/Flujen/odoo-env/releases)

[Copier](https://copier.readthedocs.io/) template for an environment that runs Odoo 18.0, 19.0
or 20.0 with the modules of several repositories.

Needs Copier 9.6 or later.

**Status:** development is ready. Production can be created, saved and recovered, but it is not
ready for a client: it has no public address, daily backup, copy outside the server nor command to
bring new code. Both are tested on the three Odoo versions. Staging will come later, as an
addition to production. See the [changelog](CHANGELOG.md).

How it works and why: [ARCHITECTURE](ARCHITECTURE.md). To change it:
[CONTRIBUTING](CONTRIBUTING.md).

## Create an environment

Copier asks for its name, the version of Odoo and what it is for. Each answer to the last one
gives different files and commands:

| | Development | Production |
| --- | --- | --- |
| Where | Your computer | The server of a client |
| Code | Your clones: a change is seen at once | Inside the image |
| Password of `admin` | `admin` | Random, shown once |
| When the computer starts | Stays stopped | Starts |
| `make init`, `up`, `stop`, `down`, `logs` | Yes | Yes |
| `make backup`, `restore` | No | Yes |

Both start with an empty database, without demo data.

For development, next to the repositories of modules you work on:

```bash
copier copy gh:Flujen/odoo-env client-dev
```

```
client-dev/   the environment
my-repo/      modules, cloned by you
```

For production, create it in the same way, choosing `production`, and keep it in a private
repository: a new server is made from it. They are separate copies, each with its own `repos.txt`.

Then follow its `README.md`.

## What it brings

| File           | What it does                                                        |
| -------------- | ------------------------------------------------------------------- |
| `README.md`    | How to start it and use it                                          |
| `Makefile`     | The commands: `make` alone lists them                               |
| `compose.yaml` | Odoo and PostgreSQL, only reachable from the computer they run in   |
| `Dockerfile`   | The official image of Odoo, with the Python libraries and, in production, the code |
| `repos.txt`    | The repositories whose modules run here                             |
| `src/odoo_env/` | What the commands do, in Python and without other libraries        |
| `.gitignore`, `.dockerignore` | What is not committed, nor sent to the image         |

It works with repositories made with [odoo-repo](https://github.com/Flujen/odoo-repo), and with
any other that has its modules in the root.

## Update an environment

With your changes committed:

```bash
copier update
```

It merges the changes of the template with yours. `repos.txt` and the data are not touched.

## License

[MIT](LICENSE)
