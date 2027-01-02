# Contributing

How to change, test and publish the template. To understand it first, read
[ARCHITECTURE](ARCHITECTURE.md).

Everything in the repository is written in English, and the tests in Python.

## Test

Needs Copier, git and, for the second one, Docker:

```bash
tests/run.py
tests/run.py 19.0
```

- The first one takes seconds: what is generated for each environment and its update, the order of the code, and each
  module, with every step of a command failing.
- The second one uses the commands with a real Odoo: it works in development, and creates,
  saves, breaks and recovers a production, also in a new server. It uses a free port and its own
  names, and deletes everything at the end.

Both use the files as they are, without committing. The CI runs them in each pull request and
on `main`, the second one in 18.0, 19.0 and 20.0.

## Change the code

[ARCHITECTURE](ARCHITECTURE.md#the-code) says where each thing goes, and a test checks it. It
has to work in Python 3.9 without other libraries, because it runs in the server as it is.

A file that only one environment uses is left out of the other in `_exclude`, in `copier.yml`. A
test checks that no file of one reaches the other.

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
copier copy --defaults -r v0.2.0 -d environment=development gh:Flujen/odoo-env development
copier copy --defaults -r v0.2.0 -d environment=production gh:Flujen/odoo-env production
```
