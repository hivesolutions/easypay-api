# AGENTS.md file

## Python Virtual Environment (venv)

The Python virtual environment for this repository is typically located in `.venv`.

## Project Structure

- `src/easypay` is the `easypay` package, published to PyPI as `easypay-api`, with its tests in `easypay.test`, the two packages in `setup.py`.
- It covers the two generations of the Easypay API, each with a class in `base.py` that extends `appier.API` and the mixin class with the calls of that generation, whose methods build the URL from `self.base_url` and call `self.get`, `self.post` or `self.delete`:
  - `API` (the legacy Easypay API, XML over `https://www.easypay.pt/_s/`) extends `MBAPI` of `mb.py`, for Multibanco references, with the credentials read with `appier.conf` from `EASYPAY_USERNAME`, `EASYPAY_PASSWORD`, `EASYPAY_CIN` and `EASYPAY_ENTITY` (or the `username`, `password`, `cin` and `entity` constructor arguments), its `request` raising an `APIError` whenever the `ep_status` of the response is not `ok0`.
  - `APIv2` (the Easypay API 2.0, JSON over `https://api.prod.easypay.pt/2.0/`) extends `PaymentAPI` of `payment.py`, for single payments (eg: Multibanco and MB WAY), its `build` adding the `AccountId` and `ApiKey` headers to every request, read with `appier.conf` from `EASYPAY_ACCOUNT_ID` and `EASYPAY_KEY` (or the `account_id` and `key` constructor arguments).
- `EASYPAY_PRODUCTION` (false by default) selects the production endpoints instead of the test ones (`http://test.easypay.pt/_s/` and `https://api.test.easypay.pt/2.0/`).
- The pending references and payments are kept in a local store, in memory in `API` and `APIv2` and in a shelve file in `ShelveAPI` and `ShelveAPIv2`, `easypay.shelve` and `easypay_v2.shelve` in the working directory by default, set with `EASYPAY_PATH` and `EASYPAY_V2_PATH` (or the `path` constructor argument), note that `ShelveAPIv2` also uses `EASYPAY_PATH` when `EASYPAY_V2_PATH` is not set.
- `get_payment` and `list_payments` of `APIv2` read that local store, hiding the remote calls with the same names in `PaymentAPI`, the remote read of a payment being `details_payment`.
- The `Scheduler` thread (`start_scheduler`) goes over the local store every minute, retrieving the details of the notified Multibanco payments of the legacy API and warning and canceling the references and payments past their `warning` and `cancel` times, the outcome reaching the application through the `paid`, `marked`, `warned` and `canceled` events (eg: `api.bind("paid", on_paid)`).
- The Easypay notifications are not signed, so their contents are never trusted: `notify_mb` checks the CIN and username and the payment details are then retrieved from Easypay, and `notify_payment` only marks a pending payment once `details_payment` has it as `paid`, keep it that way for any new notification.
- A new module must be mixed into the class of its generation in `base.py` and exported in `__init__.py`, and the type stubs of `base.py` live in `base.pyi`.
- `src/examples` holds the Appier web apps `MBApp` (`app.py`) and `MBAppV2` (`app_v2.py`) that expose the API calls as routes, they use the `EASYPAY_*` settings above and are not packaged.

## Formatting

Always format the code before committing, making sure that the Python code is properly formatted using:

```bash
pip install black
black .
```

The CI workflow checks the formatting with `black . --check`.

## Testing

To run the custom suite of unit test for Easypay API use the following sequence of commands that will install dependencies and run the appropriate test suite (last command).

Try to run the unit tests whenever making changes to the codebase, before committing new code.

```bash
pip install -r requirements.txt
pip install pytest
pytest
```

- Tests live in `src/easypay/test` (the `testpaths` of `pytest.ini`, where every `.py` file is collected) and are `unittest.TestCase` classes.
- The CI workflow runs `pytest` on CPython 2.7 and 3.5 up to the latest release and on PyPy 2.7, 3.6, 3.9, 3.10 and 3.11, so tests must not rely on Python 3 only features such as `unittest.mock`.
- Tests must never reach the real Easypay API nor use real credentials, replace the HTTP methods of the API instance with fakes instead (eg: `api.get = self._get` in `test/payment.py`).
- Run the tests without the `EASYPAY_*` settings in the environment, as the API classes read them, a set `EASYPAY_PRODUCTION` pointing them at the production endpoints.
- Never start the scheduler in the tests, and prefer the in memory `API` and `APIv2` unless the shelve storage is the one under test, as `ShelveAPI` and `ShelveAPIv2` create their shelve files in the working directory (ignored by git).
- `python setup.py test` (`test_suite` is `easypay.test`) runs the same tests, the CI workflow still runs it on Python 3.8 and older, recent setuptools no longer have it so use `pytest`.

## Style Guide

- Always update `CHANGELOG.md` according to semantic versioning, mentioning your changes in the unreleased section.
- Write commit messages using [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).
- Never bump the internal package version in `setup.py`. This is handled by the release process.
- Python files use CRLF as the line ending, except for `payment.py` that uses LF, keep the line ending of each file.
- The implementation should be done in Python 2.7+ and compatible with Python 3.13.
- No type annotations should exist in the `.py` files and if they exist they should be isolated in the `.pyi` files.
- The style should respect the black formatting.
- The implementation should be done in a way that is compatible with the existing codebase.
- Prefer `not item in list` over `item not in list`.
- Prefer `item == None` over `item is None`.
- The commenting style of the project is unique, try to keep commenting style consistent.

## Commit Messages

This project follows [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) with the following structure:

```text
<type>: <description>

<body>
```

### Commit Types

| Type       | Description                                             |
| ---------- | ------------------------------------------------------- |
| `feat`     | A new feature or functionality                          |
| `fix`      | A bug fix                                               |
| `docs`     | Documentation only changes                              |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `chore`    | Maintenance tasks, dependency updates, build changes    |
| `test`     | Adding or updating tests                                |
| `version`  | Version bump commits (reserved for releases)            |

### Guidelines

- Use lowercase for the type prefix.
- Use imperative mood in the description (e.g., "Add feature" not "Added feature").
- Keep the first line under 50 characters.
- Reference issue/PR numbers when applicable using `(#123)` at the end.
- For version releases, use the format `version: X.Y.Z`.
- Add an extra newline between subject and body.
- Make the body a series of bullet points about the commit.
- Be descriptive always making use of the body of the message.

### Examples

```text
feat: Add user authentication with OAuth 2.0 support (#138)
fix: Resolve race condition in database connection pool
docs: Add API endpoint documentation for v2 routes
refactor: Extract validation logic into reusable utility module
chore: Update dependencies to latest stable versions
test: Add integration tests for payment processing flow
version: 1.8.0
```

## Pre-Commit Checklist

Before committing, ensure that the following operations items check:

- [ ] Code is formatted with `black .`
- [ ] Tests pass: `pytest`
- [ ] CHANGELOG.md is updated in [Unreleased] section
- [ ] No debugging print statements or commented-out code
- [ ] CRLF line endings are preserved
- [ ] No type annotations in .py files (use .pyi if needed)

## New Release

To create a new release follow the following steps:

- Make sure that both the tests pass and the code formatting are valid.
- Increment (look at `CHANGELOG.md` for semver changes) the `version` value in `setup.py`.
- Move all the `CHANGELOG.md` Unreleased items that have at least one non empty item into a new section with the new version number and date, and then create new empty sub-sections (Added, Changed and Fixed) for the Unreleased section with a single empty item.
- Create a commit with the following message `version: $VERSION_NUMBER`.
- Push the commit.
- Create a new tag with the value of the new version number `$VERSION_NUMBER` (no `v` prefix) and push it, which runs the Deploy Workflow (`.github/workflows/deploy.yml`) that checks the formatting and runs the tests on Python 3.14, builds the source and wheel distributions with `python -m build` and uploads them to PyPI as `easypay-api`.
- Create a new release on the GitHub repo using the Markdown from the corresponding version entry in `CHANGELOG.md` as the description of the release and the version number as the title. Do not include the title of the release (version and date) in the description.

## License

Easypay API is licensed under the [Apache License, Version 2.0](http://www.apache.org/licenses/).
