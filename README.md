# odoo-env

[![CI](https://github.com/Flujen/odoo-env/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Flujen/odoo-env/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Flujen/odoo-env)](https://github.com/Flujen/odoo-env/releases)

[Copier](https://copier.readthedocs.io/) template for an environment that runs Odoo 18.0, 19.0
or 20.0 with the modules of several repositories.

Needs Copier 9.6 or later.

**Status:** only the development environment, tested on the three Odoo versions. Staging and
production are not done: do not use it in a server. See the [changelog](CHANGELOG.md).

How it works and why: [ARCHITECTURE](ARCHITECTURE.md). To change it:
[CONTRIBUTING](CONTRIBUTING.md).

## Create an environment

Next to the repositories of modules you work on:

```bash
copier copy gh:Flujen/odoo-env my-env
```

```
my-env/       the environment
my-repo/      modules, cloned by you
```

Then follow its `README.md`: list the repositories, prepare them and start Odoo.

## What it brings

| File           | What it does                                                        |
| -------------- | ------------------------------------------------------------------- |
| `README.md`    | How to start it and work with it                                    |
| `compose.yaml` | Odoo and PostgreSQL, only reachable from your computer              |
| `Dockerfile`   | The official image of Odoo, with the Python libraries of the modules |
| `repos.txt`    | The repositories whose modules run here                             |
| `repos.py`     | Finds or clones them, and tells Docker Compose where they are       |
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
