"""Python client for the CartIQ market API.

    >>> from cartiq import CartIQ
    >>> cartiq = CartIQ()  # reads CARTIQ_API_KEY; market defaults to "sg"
    >>> hits = cartiq.search("usb-c charger", limit=5)["hits"]  # doctest: +SKIP

Get a key at https://www.cartiq.net.
"""

from . import types
from ._client import (
    DEFAULT_BASE_URL,
    DEFAULT_MARKET,
    AsyncCartIQ,
    CartIQ,
    RateLimit,
    ResponseInfo,
    encode_params,
)
from ._error_codes import ERROR_CODES, ErrorCode, ErrorSpec, RetryHint
from ._errors import CartIQError, ClientErrorCode
from ._options import QueryValue, RequestOptions
from ._tools import TOOLS
from ._version import __version__

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_MARKET",
    "ERROR_CODES",
    "TOOLS",
    "AsyncCartIQ",
    "CartIQ",
    "CartIQError",
    "ClientErrorCode",
    "ErrorCode",
    "ErrorSpec",
    "QueryValue",
    "RateLimit",
    "RequestOptions",
    "ResponseInfo",
    "RetryHint",
    "__version__",
    "encode_params",
    "types",
]
