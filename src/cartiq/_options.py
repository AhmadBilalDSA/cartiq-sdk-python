"""Option types shared by the clients."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TypeAlias, TypedDict

QueryScalar: TypeAlias = str | int | float | bool
QueryValue: TypeAlias = QueryScalar | Sequence[QueryScalar]
"""A value a query parameter may take. Sequences are sent as repeated keys."""


class RequestOptions(TypedDict, total=False):
    """Per-call overrides, accepted by every tool method as ``request_options``."""

    request_id: str
    """Sent as ``x-request-id`` (1-64 letters, digits, ``-``, ``_``, ``.``)."""
    timeout: float
    """Seconds for this call's attempts, overriding the client's ``timeout``."""
    max_retries: int
    """Automatic retries for this call, overriding the client's ``max_retries``."""
