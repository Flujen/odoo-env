# Contributing

How to change, test and publish the template. To understand it first, read
[ARCHITECTURE](ARCHITECTURE.md).

Everything in the repository is written in English, and the tests in Python.

## Test

Needs Copier, git and, for the second one, Docker:

```bash
tests/test_template.py
tests/test_odoo.py 19.0
```

- `test_template.py` checks what is generated, that `repos.py` finds and clones the
  repositories, and the update from the last published version.
- `test_odoo.py` starts an environment with modules of two repositories, opens Odoo and changes
  the code. It uses a free port and its own names, and deletes everything at the end.

Both use the files as they are, without committing. The CI runs them in each pull request and
on `main`, the second one in 18.0, 19.0 and 20.0.

## Publish a version

Copier uses the highest tag, so a change reaches nobody until it is published. A published tag
never moves. Changes to documentation or tests need no version.

1. In the pull request, write the change in [CHANGELOG.md](CHANGELOG.md) under the new version
   and its date.
2. Merge it and wait for the CI on `main`.
3. Tag that commit and create the release with the text of the changelog:

   ```bash
   git switch main && git pull
   git tag -a v0.1.0 -m v0.1.0 && git push origin v0.1.0
   gh release create v0.1.0 --verify-tag --title v0.1.0 --notes "..."
   ```

## Regenerate the examples

Only when the generated files change enough to be worth showing. They come from a published
version, so this goes after the release:

```bash
mkdir -p examples/v0.2.0 && cd examples/v0.2.0
copier copy --defaults -r v0.2.0 gh:Flujen/odoo-env my-env
echo "OCA/server-env" >> my-env/repos.txt
```
