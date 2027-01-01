# Changelog

Versions follow [SemVer](https://semver.org/). A published tag never moves.

## v0.1.0 - 01-01-2027

- First version, only for development: Odoo 18.0, 19.0 or 20.0 and PostgreSQL with Docker
  Compose. It asks for the name and the Odoo version.
- `repos.py` uses the repositories of `repos.txt` cloned next to the environment, and clones the
  rest, with the ones they need.
