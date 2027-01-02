# Contributing

Bug reports, ideas and pull requests are welcome. This project follows a
[code of conduct](CODE_OF_CONDUCT.md).

## Reporting a bug

1. Check that it happens with the [latest version](https://pypi.org/project/bcra-connector/) and that
   there is no [issue](https://github.com/PPeitsch/bcra-connector/issues?q=is%3Aissue) about it.
2. Open one with the form. What helps most is a short piece of code that reproduces the problem,
   the full error message, and the date and time: the BCRA's API sometimes fails or changes on its own.

Remove any CUIT/CUIL and personal data before posting.

**Vulnerabilities** are not reported in public issues: see the [security policy](SECURITY.md).

## Proposing a change

For a typo or a small fix, open the pull request directly. For anything larger, open an issue first,
so that the approach is agreed on before you spend time on it.

The library covers the public APIs of the BCRA. Other data sources are out of scope.

## Development setup

Python 3.10 or newer.

```bash
git clone https://github.com/<your-user>/bcra-connector.git
cd bcra-connector
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,pandas]"
pre-commit install
```

Before pushing, run what CI runs:

```bash
pre-commit run --all-files && pytest
```

The tests marked `integration` call the live API and do not run by default. If you touch how requests
are made or responses are parsed, run them too: `pytest -m integration`.

## Pull requests

- One change per pull request, from a branch of your fork to `main`.
- Fixes and features come with tests.
- Public functions have type hints and a docstring. `black`, `isort`, `flake8` and `mypy` run in
  `pre-commit`.
- Changes that users notice go in `CHANGELOG.md`, under `Unreleased`.
- The docs are in English and Spanish. A change to a text in `docs/source` needs its translation in
  `docs/locale/es`, and `README.md` and `README.es.md` change together. If you don't speak Spanish, say
  so in the pull request and the maintainer will translate it.
- All the checks have to pass before merging.

### Commit messages

A tag, a colon and a short description in the imperative. The body, if needed, explains why:

```
[fix]: Honour Retry-After on a 503

The server asks for a wait that the backoff ignored.

Resolves: #123
```

Tags: `[feature]`, `[fix]`, `[docs]`, `[refactor]`, `[test]`, `[chore]`.

## License

By contributing you agree that your work is published under the project's [MIT license](../LICENSE), and
you confirm that you have the right to contribute it.
