"""Tests for PodPointMobileApiClient's HTTP status/error-body classification against the real
implementation (see _fakes.py for the scripted aiohttp.ClientSession stand-in) - no network I/O."""

from __future__ import annotations

import datetime

import pytest

from podpoint_mobile_api.exceptions import (
    PodPointMobileApiError,
    PodPointMobileAuthError,
    PodPointMobileConnectionError,
)

from ._fakes import FakeResponse, FakeSession, RaisesClientError, RaisesTimeout, make_client


async def test_get_returns_parsed_body_on_success() -> None:
    client = make_client(FakeSession([FakeResponse(200, [{"ppid": "PSL-000001"}])]))

    result = await client.async_list_chargers()

    assert result == [{"ppid": "PSL-000001"}]


async def test_get_rejected_twice_with_401_raises_auth_error() -> None:
    session = FakeSession([FakeResponse(401, {"error": "x"}), FakeResponse(401, {"error": "x"})])
    client = make_client(session)

    with pytest.raises(PodPointMobileAuthError):
        await client.async_list_chargers()

    assert len(session.calls) == 2


async def test_get_rejected_twice_with_403_raises_api_error() -> None:
    session = FakeSession([FakeResponse(403, {"error": "x"}), FakeResponse(403, {"error": "x"})])
    client = make_client(session)

    with pytest.raises(PodPointMobileApiError) as exc_info:
        await client.async_list_chargers()

    assert exc_info.value.status == 403
    assert len(session.calls) == 2


async def test_get_rejected_once_retries_with_fresh_token() -> None:
    session = FakeSession([FakeResponse(401, {"error": "expired"}), FakeResponse(200, [])])
    client = make_client(session)

    assert await client.async_list_chargers() == []
    client._auth.invalidate_id_token.assert_called_once_with("a-token")  # type: ignore[attr-defined]


async def test_get_500_raises_api_error_with_status() -> None:
    client = make_client(FakeSession([FakeResponse(500, {"error": "server error"})]))

    with pytest.raises(PodPointMobileApiError) as exc_info:
        await client.async_list_chargers()

    assert exc_info.value.status == 500


async def test_get_connection_failure_raises_connection_error() -> None:
    client = make_client(FakeSession([RaisesClientError()]))

    with pytest.raises(PodPointMobileConnectionError):
        await client.async_list_chargers()


async def test_get_timeout_raises_connection_error() -> None:
    client = make_client(FakeSession([RaisesTimeout()]))

    with pytest.raises(PodPointMobileConnectionError):
        await client.async_list_chargers()


async def test_requests_carry_a_total_timeout() -> None:
    session = FakeSession([FakeResponse(200, [])])

    await make_client(session).async_list_chargers()

    _method, _args, kwargs = session.calls[0]
    assert kwargs["timeout"].total == 30


async def test_write_401_raises_auth_error() -> None:
    client = make_client(FakeSession([FakeResponse(401, None), FakeResponse(401, None)]))

    with pytest.raises(PodPointMobileAuthError):
        await client.async_delete_charge_override("PSL-000001")


async def test_write_success_completes_without_a_body() -> None:
    session = FakeSession([FakeResponse(204, None)])
    client = make_client(session)

    await client.async_delete_charge_override("PSL-000001")

    assert len(session.calls) == 1


async def test_post_for_response_returns_parsed_body() -> None:
    client = make_client(FakeSession([FakeResponse(200, {"sessions": {"user_id": 1, "id": "s1"}})]))

    result = await client.async_create_api3_session("driver@example.com", "hunter2")

    assert result == {"sessions": {"user_id": 1, "id": "s1"}}


async def test_post_for_response_non_dict_body_raises_api_error() -> None:
    client = make_client(FakeSession([FakeResponse(200, ["not", "a", "dict"])]))

    with pytest.raises(PodPointMobileApiError):
        await client.async_create_api3_session("driver@example.com", "hunter2")


async def test_create_charge_override_sends_both_times() -> None:
    session = FakeSession([FakeResponse(204, None)])
    client = make_client(session)

    await client.async_create_charge_override(
        "PSL-000001",
        requested_at=datetime.datetime(2026, 1, 1, 12, 0, tzinfo=datetime.UTC),
        end_at=datetime.datetime(2026, 1, 1, 13, 0, tzinfo=datetime.UTC),
    )

    _method, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {
        "requestedAt": "2026-01-01T12:00:00+00:00",
        "endAt": "2026-01-01T13:00:00+00:00",
    }


async def test_always_on_omits_end_at() -> None:
    session = FakeSession([FakeResponse(204, None)])
    client = make_client(session)

    await client.async_set_always_on(
        "PSL-000001", datetime.datetime(2026, 1, 1, 12, 0, tzinfo=datetime.UTC)
    )

    _method, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {"requestedAt": "2026-01-01T12:00:00+00:00"}


@pytest.mark.parametrize("status", [429, 502, 503, 504])
async def test_availability_statuses_raise_connection_error(status: int) -> None:
    client = make_client(FakeSession([FakeResponse(status, {"error": "busy"})]))

    with pytest.raises(PodPointMobileConnectionError):
        await client.async_list_chargers()


@pytest.mark.parametrize("status", [404, 412, 500, 501])
async def test_other_error_statuses_raise_api_error_with_status(status: int) -> None:
    client = make_client(FakeSession([FakeResponse(status, {"error": "no"})]))

    with pytest.raises(PodPointMobileApiError) as exc_info:
        await client.async_list_chargers()

    assert exc_info.value.status == status


async def test_get_with_a_non_json_body_raises_api_error() -> None:
    client = make_client(FakeSession([FakeResponse(200, None, not_json=True)]))

    with pytest.raises(PodPointMobileApiError) as exc_info:
        await client.async_list_chargers()

    assert exc_info.value.status == 200


async def test_write_with_a_non_json_success_body_completes() -> None:
    client = make_client(FakeSession([FakeResponse(200, None, not_json=True)]))

    await client.async_delete_charge_override("PSL-000001")


async def test_post_for_response_with_a_non_json_body_raises_api_error() -> None:
    client = make_client(FakeSession([FakeResponse(200, None, not_json=True)]))

    with pytest.raises(PodPointMobileApiError):
        await client.async_create_api3_session("you@example.com", "hunter2")


async def test_path_segments_are_escaped() -> None:
    session = FakeSession([FakeResponse(200, {})])
    client = make_client(session)

    await client.async_connectivity_status("PSL/../x?y")

    _method, args, _kwargs = session.calls[0]
    assert args[1].endswith("/chargers/PSL%2F..%2Fx%3Fy/connectivity-status-v2")


async def test_numeric_path_segments_are_unchanged() -> None:
    session = FakeSession([FakeResponse(200, {})])
    client = make_client(session)

    await client.async_pod_detail_api3(1234)

    _method, args, _kwargs = session.calls[0]
    assert args[1].endswith("/api3/v5/pods/1234")


async def test_set_remote_lock_sends_off_mode() -> None:
    session = FakeSession([FakeResponse(204, None)])

    await make_client(session).async_set_remote_lock("PSL-000001", True)

    _kind, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {"offMode": True}


async def test_set_vehicle_intents_sends_the_details() -> None:
    session = FakeSession([FakeResponse(204, None)])
    details = [{"dayOfWeek": "MONDAY", "chargeByTime": "07:00:00", "chargeKWh": 30.0}]

    await make_client(session).async_set_vehicle_intents("PSL-000001", "vehicle-1", details)

    _kind, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {"intentDetails": details}


async def test_set_vehicle_charge_limit_sends_the_percentage() -> None:
    session = FakeSession([FakeResponse(204, None)])

    await make_client(session).async_set_vehicle_charge_limit("PSL-000001", "vehicle-1", 80)

    _kind, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {"vehicle": {"chargeState": {"chargeLimitPercent": 80}}}


async def test_set_charge_priority_max_price_sends_the_price() -> None:
    session = FakeSession([FakeResponse(204, None)])

    await make_client(session).async_set_charge_priority_max_price("PSL-000001", 0.15)

    _kind, _args, kwargs = session.calls[0]
    assert kwargs["json"] == {"maxPrice": 0.15}


async def test_api3_pods_passes_the_include_option() -> None:
    session = FakeSession([FakeResponse(200, {})])

    await make_client(session).async_api3_pods(1234, include="charges")

    _kind, _args, kwargs = session.calls[0]
    assert kwargs["params"]["include"] == "charges"
