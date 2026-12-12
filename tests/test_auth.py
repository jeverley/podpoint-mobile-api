"""Tests for PodPointMobileAuth against the real implementation (see _fakes.py for the scripted
aiohttp.ClientSession stand-in) - no network I/O."""

from __future__ import annotations

from typing import Any, cast
from unittest.mock import MagicMock

import aiohttp
import pytest

from podpoint_mobile_api.auth import PodPointMobileAuth
from podpoint_mobile_api.exceptions import (
    PodPointMobileAuthError,
    PodPointMobileConnectionError,
    PodPointMobileMfaRequiredError,
)

from ._fakes import FakeResponse, FakeSession, RaisesClientError, RaisesTimeout


def _auth(session: FakeSession) -> PodPointMobileAuth:
    return PodPointMobileAuth(cast(aiohttp.ClientSession, session), "driver@example.com", "hunter2")


async def test_sign_in_on_first_call() -> None:
    session = FakeSession(
        [FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"})]
    )
    auth = _auth(session)

    token = await auth.async_get_id_token()

    assert token == "id1"
    assert session.calls[0][0] == "post"


async def test_refresh_used_once_a_refresh_token_is_held() -> None:
    session = FakeSession([FakeResponse(200, {"id_token": "id2", "expires_in": "3600"})])
    auth = _auth(session)
    auth.import_tokens({"refresh_token": "ref1", "expires_at": "2000-01-01T00:00:00+00:00"})

    token = await auth.async_get_id_token()

    assert token == "id2"


async def test_rejected_refresh_token_falls_back_to_sign_in() -> None:
    session = FakeSession(
        [
            FakeResponse(400, {"error": "invalid_grant"}),
            FakeResponse(200, {"idToken": "id3", "refreshToken": "ref3", "expiresIn": "3600"}),
        ]
    )
    auth = _auth(session)
    auth.import_tokens({"refresh_token": "expired", "expires_at": "2000-01-01T00:00:00+00:00"})

    token = await auth.async_get_id_token()

    assert token == "id3"
    assert len(session.calls) == 2  # refresh attempted, then a real sign-in


async def test_network_error_during_refresh_does_not_fall_back_to_sign_in() -> None:
    """A network-level failure isn't the same as Firebase actually rejecting the refresh
    token - falling back to a full password sign-in on every network blip would be wasteful
    and would mask the real cause."""
    session = FakeSession([RaisesClientError()])
    auth = _auth(session)
    auth.import_tokens({"refresh_token": "ref1", "expires_at": "2000-01-01T00:00:00+00:00"})

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()
    assert len(session.calls) == 1  # no sign-in attempt made


async def test_malformed_refresh_response_raises_auth_error_not_key_error() -> None:
    """A malformed 200 body from the refresh endpoint must surface as PodPointMobileAuthError, not
    propagate a raw KeyError past async_get_id_token's own exception handling - falls through
    to a real sign-in, same as an explicitly-rejected refresh token would."""
    session = FakeSession(
        [
            FakeResponse(200, {"unexpected": "shape"}),
            FakeResponse(200, {"idToken": "id4", "refreshToken": "ref4", "expiresIn": "3600"}),
        ]
    )
    auth = _auth(session)
    auth.import_tokens({"refresh_token": "ref1", "expires_at": "2000-01-01T00:00:00+00:00"})

    token = await auth.async_get_id_token()

    assert token == "id4"


async def test_rejected_sign_in_raises_auth_error() -> None:
    session = FakeSession([FakeResponse(400, {"error": {"message": "INVALID_PASSWORD"}})])
    auth = _auth(session)

    with pytest.raises(PodPointMobileAuthError):
        await auth.async_get_id_token()


async def test_network_error_during_sign_in_is_connection_error() -> None:
    session = FakeSession([RaisesClientError()])
    auth = _auth(session)

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()


async def test_sign_in_timeout_is_connection_error() -> None:
    session = FakeSession([RaisesTimeout()])
    auth = _auth(session)

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()


async def test_sign_in_missing_expires_in_does_not_crash_the_change_callback() -> None:
    """A 200 sign-in response missing expiresIn leaves expires_at unset (not a guessed 3600s) -
    export_tokens() then returns None, and the on_token_change callback must be skipped
    gracefully rather than crashing on an assumption that tokens are always exportable after a
    successful sign-in."""
    session = FakeSession([FakeResponse(200, {"idToken": "id5", "refreshToken": "ref5"})])
    on_token_change = MagicMock()
    auth = PodPointMobileAuth(
        cast(aiohttp.ClientSession, session),
        "driver@example.com",
        "hunter2",
        on_token_change=on_token_change,
    )

    token = await auth.async_get_id_token()

    assert token == "id5"
    on_token_change.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [
        FakeResponse(503, {"error": "unavailable"}),
        FakeResponse(429, None),
        FakeResponse(400, {"error": {"message": "TOO_MANY_ATTEMPTS_TRY_LATER"}}),
        FakeResponse(502, None, not_json=True),
    ],
    ids=["503", "429", "too-many-attempts", "non-json-502"],
)
async def test_server_side_sign_in_failure_is_connection_error(response: FakeResponse) -> None:
    auth = _auth(FakeSession([response]))

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()


async def test_server_side_refresh_failure_is_connection_error_without_sign_in() -> None:
    session = FakeSession([FakeResponse(503, {"error": "unavailable"})])
    auth = _auth(session)
    auth.import_tokens({"refresh_token": "ref1", "expires_at": "2000-01-01T00:00:00+00:00"})

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()
    assert len(session.calls) == 1


async def test_sign_in_needing_a_second_factor_raises_mfa_required() -> None:
    body = {"mfaPendingCredential": "pending", "mfaInfo": [{"phoneInfo": "+*******1234"}]}
    auth = _auth(FakeSession([FakeResponse(200, body)]))

    with pytest.raises(PodPointMobileMfaRequiredError):
        await auth.async_get_id_token()


async def test_sign_in_200_without_token_is_connection_error() -> None:
    auth = _auth(FakeSession([FakeResponse(200, {"unexpected": "shape"})]))

    with pytest.raises(PodPointMobileConnectionError):
        await auth.async_get_id_token()


async def test_invalidate_id_token_forces_refresh() -> None:
    session = FakeSession(
        [
            FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"}),
            FakeResponse(200, {"id_token": "id2", "expires_in": "3600"}),
        ]
    )
    auth = _auth(session)
    assert await auth.async_get_id_token() == "id1"

    auth.invalidate_id_token()

    assert await auth.async_get_id_token() == "id2"


async def test_invalidate_with_a_stale_token_keeps_the_current_one() -> None:
    session = FakeSession(
        [FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"})]
    )
    auth = _auth(session)
    assert await auth.async_get_id_token() == "id1"

    auth.invalidate_id_token("an-older-token")

    assert await auth.async_get_id_token() == "id1"
    assert len(session.calls) == 1


@pytest.mark.parametrize(
    "expires_at", ["2099-01-01T00:00:00", "2099-01-01T00:00:00+00:00", "2099-01-01T01:00:00+01:00"]
)
async def test_imported_token_that_has_not_expired_is_used_without_a_request(
    expires_at: str,
) -> None:
    session = FakeSession([])
    auth = _auth(session)
    auth.import_tokens({"id_token": "saved", "refresh_token": "ref1", "expires_at": expires_at})

    assert await auth.async_get_id_token() == "saved"
    assert session.calls == []


async def test_imported_expiry_that_is_not_a_timestamp_is_ignored() -> None:
    session = FakeSession([FakeResponse(200, {"id_token": "fresh", "expires_in": "3600"})])
    auth = _auth(session)
    auth.import_tokens({"id_token": "saved", "refresh_token": "ref1", "expires_at": 12345})

    assert await auth.async_get_id_token() == "fresh"


async def test_exported_expiry_carries_a_utc_offset() -> None:
    session = FakeSession(
        [FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"})]
    )
    auth = _auth(session)
    await auth.async_get_id_token()

    tokens = auth.export_tokens()

    assert tokens is not None
    assert tokens["expires_at"].endswith("+00:00")


async def test_token_change_callback_receives_the_exported_tokens() -> None:
    saved: list[dict[str, Any]] = []
    session = FakeSession(
        [FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"})]
    )
    auth = PodPointMobileAuth(
        cast(aiohttp.ClientSession, session),
        "driver@example.com",
        "hunter2",
        on_token_change=saved.append,
    )

    await auth.async_get_id_token()

    assert len(saved) == 1
    assert saved[0]["id_token"] == "id1"
    assert saved[0]["refresh_token"] == "ref1"
    assert saved[0]["expires_at"].endswith("+00:00")


@pytest.mark.parametrize("data", [None, "not a dict", {"id_token": "saved"}, {"refresh_token": ""}])
async def test_unusable_imported_tokens_are_ignored(data: Any) -> None:
    session = FakeSession(
        [FakeResponse(200, {"idToken": "id1", "refreshToken": "ref1", "expiresIn": "3600"})]
    )
    auth = _auth(session)
    auth.import_tokens(data)

    assert await auth.async_get_id_token() == "id1"
    assert session.calls[0][0] == "post"
