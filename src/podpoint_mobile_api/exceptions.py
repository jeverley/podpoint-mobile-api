"""Exceptions for the podpoint-mobile-api client."""

from __future__ import annotations


class PodPointMobileError(Exception):
    """Base class for every error this client raises."""


class PodPointMobileAuthError(PodPointMobileError):
    """Firebase or mobile-api rejected the account's credentials."""


class PodPointMobileMfaRequiredError(PodPointMobileAuthError):
    """The password was accepted but the account also needs an SMS code.

    Pod Point accepts the SMS step only from its own app, so this client can't complete it.
    """


class PodPointMobileConnectionError(PodPointMobileError):
    """No response, a timeout, or an availability failure.

    An availability failure is a 429, 502, 503 or 504 from Pod Point or Firebase.
    """


class PodPointMobileApiError(PodPointMobileError):
    """An HTTP error response from a Pod Point API.

    Carries the HTTP status and the response body, parsed if it was JSON.
    """

    def __init__(self, status: int, body: object) -> None:
        self.status = status
        self.body = body
        super().__init__(f"mobile-api error {status}: {body!r}")
