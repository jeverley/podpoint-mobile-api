"""Every public endpoint method makes the request its own docstring describes.

Each docstring starts with the verb and path, such as `GET /chargers/{ppid}/tariffs`. The test
calls the method with sample arguments and checks the verb and URL that go out.
"""

from __future__ import annotations

import datetime
import inspect
import re
from typing import Any
from urllib.parse import parse_qs, quote

import pytest

from podpoint_mobile_api import PodPointMobileApiClient
from podpoint_mobile_api.const import MOBILE_API_BASE_URL

from ._fakes import FakeResponse, FakeSession, make_client

DOCSTRING_REQUEST = re.compile(r"^(GET|POST|PUT|PATCH|DELETE) (/[^\s,]*?)[.,]?(?:\s|$)")


def _endpoint_methods() -> list[str]:
    return sorted(
        name
        for name, _ in inspect.getmembers(PodPointMobileApiClient, inspect.iscoroutinefunction)
        if name.startswith("async_")
    )


def _sample(name: str, annotation: str) -> Any:
    kind = annotation.replace(" ", "")
    if kind.startswith("datetime.datetime"):
        return datetime.datetime(2026, 1, 1, 12, tzinfo=datetime.UTC)
    if kind.startswith("datetime.date"):
        return datetime.date(2026, 1, 1)
    if kind.startswith("bool"):
        return True
    if kind.startswith("int"):
        return 7
    if kind.startswith("float"):
        return 1.5
    if kind.startswith("list"):
        return []
    if kind.startswith("dict"):
        return {}
    return f"{name}-value"


def _sample_arguments(method: Any) -> dict[str, Any]:
    return {
        name: _sample(name, str(parameter.annotation))
        for name, parameter in inspect.signature(method).parameters.items()
        if name != "self" and parameter.default is inspect.Parameter.empty
    }


def _expected_path(template: str, arguments: dict[str, Any]) -> str:
    def substitute(match: re.Match[str]) -> str:
        snake = re.sub(r"([A-Z])", lambda c: "_" + c.group(1).lower(), match.group(1))
        return quote(str(arguments[snake]), safe="")

    return re.sub(r"\{(\w+)\}", substitute, template)


@pytest.mark.parametrize("name", _endpoint_methods())
async def test_method_makes_the_request_its_docstring_describes(name: str) -> None:
    method = getattr(PodPointMobileApiClient, name)
    described = DOCSTRING_REQUEST.match(inspect.getdoc(method) or "")
    assert described, f"{name}: the docstring must start with a verb and a path"
    verb, described_path = described.groups()
    template, _, query = described_path.partition("?")
    arguments = _sample_arguments(method)
    session = FakeSession([FakeResponse(200, {})])
    client = make_client(session)

    await getattr(client, name)(**arguments)

    assert len(session.calls) == 1
    _kind, args, kwargs = session.calls[0]
    assert args[0] == verb
    assert args[1] == MOBILE_API_BASE_URL + _expected_path(template, arguments)
    for key in parse_qs(query, keep_blank_values=True):
        assert key in kwargs["params"], f"{name}: the docstring describes the {key} parameter"


def test_there_are_endpoint_methods() -> None:
    assert len(_endpoint_methods()) >= 40
