"""The error raised for every refused or failed call."""

from __future__ import annotations

import contextlib
import email.utils
import json
import time
from collections.abc import Mapping
from typing import Any, Literal, TypeAlias

from ._error_codes import ERROR_CODES, ErrorCode, RetryHint

ClientErrorCode: TypeAlias = Literal["connection_error", "client_timeout", "unexpected_response"]
"""Codes the SDK raises itself when no API refusal was received.

- ``connection_error``: the request never got an HTTP response (DNS, TLS, reset...).
- ``client_timeout``: no response arrived within ``timeout``.
- ``unexpected_response``: a response that is not the API's ``{code, error}`` shape, such as a
  proxy's HTML error page, or a 200 whose body is not JSON.
"""


class CartIQError(Exception):
    """A refused or failed call. Branch on ``code`` (stable), not on the message (may change).

    Attributes:
        code: The API's refusal code (see ``ERROR_CODES``) or a :data:`ClientErrorCode`.
        message: The refusal as a sentence for a person.
        status: HTTP status, or ``0`` when no response was received.
        retry: What to do next: ``never``, ``after_header``, ``backoff`` or
            ``after_publication``. The client already retried ``backoff`` and ``after_header``.
        request_id: The response's ``x-request-id``. Quote it when reporting a problem.
        retry_after: Seconds from the ``retry-after`` header, when one was sent.
        body: The parsed response body, when there was one.
    """

    code: ErrorCode | ClientErrorCode | str
    message: str
    status: int
    retry: RetryHint
    request_id: str | None
    retry_after: float | None
    body: Any

    def __init__(
        self,
        code: ErrorCode | ClientErrorCode | str,
        message: str,
        *,
        status: int,
        retry: RetryHint,
        request_id: str | None = None,
        retry_after: float | None = None,
        body: Any = None,
    ) -> None:
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message
        self.status = status
        self.retry = retry
        self.request_id = request_id
        self.retry_after = retry_after
        self.body = body

    @property
    def retryable(self) -> bool:
        """True for refusals the client retries automatically (``backoff``, ``after_header``)."""
        return self.retry in ("backoff", "after_header")

    def __repr__(self) -> str:
        return (
            f"CartIQError(code={self.code!r}, status={self.status}, retry={self.retry!r}, "
            f"request_id={self.request_id!r}, message={self.message!r})"
        )


def parse_retry_after(value: str | None, now: float | None = None) -> float | None:
    """Parse a ``retry-after`` header (delta-seconds or an HTTP date) into seconds."""
    if value is None or not value.strip():
        return None
    value = value.strip()
    try:
        seconds = float(value)
    except ValueError:
        pass
    else:
        return seconds if seconds >= 0 else None
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    current = time.time() if now is None else now
    return max(0.0, when.timestamp() - current)


def _fallback_retry(status: int, retry_after: float | None) -> RetryHint:
    """Retry hint for a code this SDK version does not know, or a body that is not a refusal."""
    if status == 429:
        return "never" if retry_after is None else "after_header"
    if status in (500, 502, 503, 504):
        return "backoff" if retry_after is None else "after_header"
    return "never"


def error_from_response(status: int, headers: Mapping[str, str], text: str) -> CartIQError:
    """Build a :class:`CartIQError` from a non-2xx response."""
    request_id = headers.get("x-request-id")
    retry_after = parse_retry_after(headers.get("retry-after"))
    body: Any = text
    with contextlib.suppress(ValueError):
        body = json.loads(text)
    if (
        isinstance(body, dict)
        and isinstance(body.get("code"), str)
        and isinstance(body.get("error"), str)
    ):
        code: str = body["code"]
        known = ERROR_CODES.get(code)  # type: ignore[call-overload]
        return CartIQError(
            code,
            body["error"],
            status=status,
            retry=known.retry if known else _fallback_retry(status, retry_after),
            request_id=request_id,
            retry_after=retry_after,
            body=body,
        )
    return CartIQError(
        "unexpected_response",
        f"HTTP {status} without an API error body",
        status=status,
        retry=_fallback_retry(status, retry_after),
        request_id=request_id,
        retry_after=retry_after,
        body=body,
    )
