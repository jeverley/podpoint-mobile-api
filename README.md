# podpoint-mobile-api

[![CI](https://github.com/jeverley/podpoint-mobile-api/actions/workflows/ci.yml/badge.svg)](https://github.com/jeverley/podpoint-mobile-api/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/podpoint-mobile-api.svg)](https://pypi.org/project/podpoint-mobile-api/)
[![Python](https://img.shields.io/pypi/pyversions/podpoint-mobile-api.svg)](https://pypi.org/project/podpoint-mobile-api/)
[![License](https://img.shields.io/pypi/l/podpoint-mobile-api.svg)](LICENSE)

Unofficial async Python client for the API behind Pod Point's Pod Home app
(`mobile-api.pod-point.com`). It signs in with your Pod Home email and password, and its only
dependency is `aiohttp`.

> This is an unofficial library. It is not affiliated with, endorsed by or supported by Pod
> Point. It uses the same service as the Pod Home app and can stop working at any time. Use it at
> your own risk. Pod Point and Pod Home are trademarks of their owners.

It is the client behind the [Pod Home integration for Home Assistant](https://github.com/jeverley/ha-pod-home).

## Installation

```console
$ pip install podpoint-mobile-api
```

Python 3.12 or later.

## Usage

```python
import aiohttp

from podpoint_mobile_api import PodPointMobileApiClient, PodPointMobileAuth


async def main() -> None:
    async with aiohttp.ClientSession() as session:
        auth = PodPointMobileAuth(session, "you@example.com", "your-password")
        api = PodPointMobileApiClient(session, auth)
        for charger in await api.async_list_chargers():
            print(charger["ppid"])
```

`PodPointMobileAuth` signs in and refreshes the Firebase token as needed. It never stores tokens
itself: save `auth.export_tokens()` (a JSON-serializable dict) and pass it back with
`auth.import_tokens()` after construction to skip the password sign-in on the next start.

## What it covers

Reading a charger's connectivity, charges and statistics, tariffs, schedules, firmware,
smart-charging preferences and vehicles, and the account's balance and rewards. Writing a charge
override (a boost), Always on, remote lock, a vehicle's charge limit and Ready by, and the Smart
Charging price limit. The write methods change what a real charger does, so call them only on
purpose. Remote lock is a Solo 3S feature and is untested on real hardware.

## Errors

Every error derives from `PodPointMobileError`:

| Exception | Meaning |
|---|---|
| `PodPointMobileAuthError` | The credentials were rejected. |
| `PodPointMobileMfaRequiredError` | A subclass of `PodPointMobileAuthError`: the password was accepted but the account uses two-step verification. Pod Point accepts the SMS step only from its own app, so the account can't sign in here until two-step verification is turned off in the original Pod Point app. |
| `PodPointMobileConnectionError` | No response, a timeout, or a 429, 502, 503 or 504. Retry later. |
| `PodPointMobileApiError` | Any other HTTP error response. It carries the `status` and the parsed `body`. |

## Development

Install [Poetry](https://python-poetry.org/), then:

```console
$ poetry install
$ poetry run pre-commit install
$ poetry run pytest
```

The tests use a scripted stand-in for the aiohttp session, so they need no Pod Point account.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
