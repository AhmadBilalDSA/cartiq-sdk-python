"""Every `/markets/{jurisdiction}/v1/<tool>` path in the spec has a client method."""

from __future__ import annotations

import asyncio
import inspect
from typing import Any

import pytest

import cartiq
from cartiq import TOOLS, AsyncCartIQ, CartIQ

from .conftest import Recorder, load_spec, make, make_async

SPEC = load_spec()
PREFIX = "/markets/{jurisdiction}/v1/"
SPEC_TOOLS = {
    path[len(PREFIX) :]: [p for p in item["get"].get("parameters", []) if p["in"] == "query"]
    for path, item in SPEC["paths"].items()
    if path.startswith(PREFIX)
}


def dummy_args(params: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        p["name"]: (["a", "b"] if p["schema"].get("type") == "array" else "x")
        for p in params
        if p.get("required")
    }


def test_spec_has_tools() -> None:
    assert len(SPEC_TOOLS) >= 18


def test_tools_constant_matches_spec() -> None:
    assert set(TOOLS) == set(SPEC_TOOLS)


@pytest.mark.parametrize("tool", sorted(SPEC_TOOLS))
def test_sync_method_calls_its_path(tool: str) -> None:
    params = SPEC_TOOLS[tool]
    method = getattr(CartIQ, tool, None)
    assert callable(method), f"CartIQ.{tool} is missing"
    accepted = set(inspect.signature(method).parameters)
    assert {p["name"] for p in params} <= accepted, f"{tool} is missing parameters"
    rec = Recorder()
    getattr(make(rec), tool)(**dummy_args(params))
    assert rec.last.url.path == f"/markets/sg/v1/{tool}"
    for p in params:
        if p.get("required"):
            assert p["name"] in rec.last.url.params


@pytest.mark.parametrize("tool", sorted(SPEC_TOOLS))
def test_async_method_calls_its_path(tool: str) -> None:
    params = SPEC_TOOLS[tool]
    method = getattr(AsyncCartIQ, tool, None)
    assert method is not None and inspect.iscoroutinefunction(method), f"AsyncCartIQ.{tool}"
    rec = Recorder()

    async def run() -> None:
        async with make_async(rec) as c:
            await getattr(c, tool)(**dummy_args(params))

    asyncio.run(run())
    assert rec.last.url.path == f"/markets/sg/v1/{tool}"


def test_only_the_production_server() -> None:
    assert SPEC["servers"] == [{"description": "production", "url": "https://serve.cartiq.net"}]


def test_every_response_schema_has_a_type() -> None:
    for path, item in SPEC["paths"].items():
        if not path.startswith(PREFIX):
            continue
        ref = item["get"]["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
        assert hasattr(cartiq.types, ref.rsplit("/", 1)[-1])
