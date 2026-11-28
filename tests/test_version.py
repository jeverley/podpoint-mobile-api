"""The package exposes its version, which semantic-release keeps in step with pyproject.toml."""

import re

import podpoint_mobile_api


def test_version_is_a_semantic_version() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", podpoint_mobile_api.__version__)
