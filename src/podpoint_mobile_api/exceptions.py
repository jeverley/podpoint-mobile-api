"""Exceptions for the podpoint-mobile-api client."""

from __future__ import annotations


class PodPointMobileError(Exception):
    """Base class for every error this client raises."""


class PodPointMobileAuthError(PodPointMobileError):
    """Firebase or mobile-api rejected the account's credentials."""


class PodPointMobileConnectionError(PodPointMobileError):
    """Pod Point or Firebase couldn't be reached, timed out, or failed server-side."""


class PodPointMobileApiError(PodPointMobileError):
    """An HTTP error response from a Pod Point API.

    Carries the HTTP status and the response body, parsed if it was JSON.
    """

    def __init__(self, status: int, body: object) -> None:
        self.status = status
        self.body = body
        super().__init__(f"mobile-api error {status}: {body!r}")
