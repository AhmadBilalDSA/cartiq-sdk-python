from __future__ import annotations

import asyncio
import email.utils

import httpx
import pytest

from cartiq import ERROR_CODES, CartIQError

from .conftest import Recorder, load_spec, make, make_async, refusal, reply

NON_RETRYABLE = [
    (code, spec.status, spec.retry)
    for code, spec in ERROR_CODES.items()
    if spec.retry in ("never", "after_publication")
]


def test_error_table_matches_spec() -> None:
    codes = load_spec()["components"]["schemas"]["Error"]["properties"]["code"]["oneOf"]
    from_spec = {c["const"]: (c["x-status"], c["x-retry"]) for c in codes}
    assert {k: (v.status, v.retry) for k, v in ERROR_CODES.items()} == from_spec


@pytest.mark.parametrize(("code", "status", "retry"), NON_RETRYABLE)
def test_maps_refusals_without_retrying(
    code: str, status: int, retry: str, sleeps: list[float]
) -> None:
    rec = Recorder(refusal(code, status, {"x-request-id": "rid-9"}))
    with pytest.raises(CartIQError) as info:
        make(rec, max_retries=3).search("x")
    e = info.value
    assert e.code == code
    assert e.status == status
    assert e.retry == retry
    assert e.request_id == "rid-9"
    assert e.message == f"refused: {code}"
    assert str(e) == f"[{code}] refused: {code}"
    assert e.body == {"code": code, "error": f"refused: {code}"}
    assert not e.retryable
    assert len(rec.requests) == 1
    assert sleeps == []


def test_unknown_code_keeps_code_and_uses_status() -> None:
    with pytest.raises(CartIQError) as info:
        make(Recorder(refusal("brand_new_code", 409)), max_retries=0).describe()
    assert (info.value.code, info.value.status, info.value.retry) == (
        "brand_new_code",
        409,
        "never",
    )


def test_non_json_error_body() -> None:
    rec = Recorder(httpx.Response(502, text="<html>bad gateway</html>"))
    with pytest.raises(CartIQError) as info:
        make(rec, max_retries=0).describe()
    assert info.value.code == "unexpected_response"
    assert info.value.status == 502
    assert info.value.retry == "backoff"
    assert info.value.body == "<html>bad gateway</html>"


def test_ok_with_non_json_body() -> None:
    with pytest.raises(CartIQError) as info:
        make(Recorder(httpx.Response(200, text="not json"))).describe()
    assert info.value.code == "unexpected_response"
    assert info.value.retry == "never"


def test_connection_error() -> None:
    with pytest.raises(CartIQError) as info:
        make(Recorder(httpx.ConnectError("refused")), max_retries=0).describe()
    assert info.value.code == "connection_error"
    assert info.value.status == 0
    assert isinstance(info.value.__cause__, httpx.ConnectError)


def test_timeout() -> None:
    with pytest.raises(CartIQError) as info:
        make(Recorder(httpx.ReadTimeout("slow")), max_retries=0).describe()
    assert info.value.code == "client_timeout"
    assert info.value.retry == "backoff"


def test_async_error_mapping() -> None:
    async def run() -> CartIQError:
        async with make_async(Recorder(refusal("invalid_key", 401))) as c:
            try:
                await c.describe()
            except CartIQError as e:
                return e
        raise AssertionError("no error")

    e = asyncio.run(run())
    assert (e.code, e.status, e.retry) == ("invalid_key", 401, "never")


def test_success_is_not_an_error() -> None:
    assert dict(make(Recorder(reply({"ok": True}))).describe()) == {"ok": True}


def test_parse_retry_after() -> None:
    from cartiq._errors import parse_retry_after

    assert parse_retry_after(None) is None
    assert parse_retry_after("") is None
    assert parse_retry_after("7") == 7
    assert parse_retry_after("-1") is None
    assert parse_retry_after("soon") is None
    now = 1_767_225_600.0  # 2026-01-01T00:00:00Z
    assert parse_retry_after(email.utils.formatdate(now + 30, usegmt=True), now=now) == 30


def test_repr() -> None:
    e = CartIQError("draining", "bye", status=503, retry="backoff", request_id="r")
    assert "draining" in repr(e)
    assert e.retryable
