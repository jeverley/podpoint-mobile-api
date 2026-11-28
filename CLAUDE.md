# CLAUDE.md

`podpoint-mobile-api`: an unofficial async client for `mobile-api.pod-point.com`, the API
behind Pod Point's Pod Home app. Firebase email/password sign-in, then the app's own endpoints.
Its only dependency is `aiohttp`; it has no Home Assistant dependency. The Home Assistant
integration `jeverley/ha-pod-home` is its main user.
It follows the layout and tooling of Home Assistant's libraries: Poetry, `src/` layout, typed,
pytest, mypy, ruff, pre-commit, python-semantic-release.

## Rules

- Commit messages follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`,
  `chore:`); releases are made from them. Do not bump the version by hand.
- Commit as `jeverley <46714706+jeverley@users.noreply.github.com>`.
- Work on a feature branch; ask before merging anything more than trivial.
- Never handle the user's Pod Point password: no typing it into a command, no relaying it from
  a message. Scripts that need it prompt with `getpass` and are run by the user.
- The write methods (charge overrides, remote lock, Always on, vehicle intents) change what a
  real charger does. Don't call them against a real account without the user asking for that
  specific action. A write stays marked untested until the user has confirmed it live.
- Errors: `PodPointMobileAuthError` is a rejected credential, `PodPointMobileConnectionError` is no
  response, a timeout or a 429, 502, 503 or 504, `PodPointMobileApiError` is any other HTTP error.
  Keep to that split. A 501 stays an `ApiError`: it means the charger doesn't support the call.
- Docstrings, comments and tests describe what the API does, never how that was worked out.
  Prefer `None` over a guessed value, and mark anything unconfirmed.
- A comment states one fact. It never states a comparison, an alternative that was considered,
  or why one approach was chosen over another.
- Docs, comments and tests use example identifiers only (such as `PSL-000001` and
  `you@example.com`), never real ones.
- Before committing: `ruff check .`, `ruff format --check .`, `mypy src tests`, `pytest`.
- No em dashes, and no `--` in their place.
