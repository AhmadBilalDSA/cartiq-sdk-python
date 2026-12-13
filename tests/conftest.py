from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest

import cartiq._client as client_module
from cartiq import AsyncCartIQ, CartIQ

BASE = "https://api.example.com"

Reply = httpx.Response | Exception


def reply(
    body: Any = None, status: int = 200, headers: dict[str, str] | None = None
) -> httpx.Response:
    return httpx.Response(status, json={} if body is None else body, headers=headers)


def refusal(code: str, status: int, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(status, json={"code": code, "error": f"refused: {code}"}, headers=headers)


class Recorder:
    """A MockTransport handler answering from a queue; the last reply repeats."""

    def __init__(self, *replies: Reply) -> None:
        self.replies: list[Reply] = list(replies) or [reply()]
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        nxt = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(nxt, Exception):
            raise nxt
        return httpx.Response(
            nxt.status_code, headers=nxt.headers, content=nxt.content, request=request
        )

    @property
    def last(self) -> httpx.Request:
        return self.requests[-1]


def make(recorder: Recorder, **kwargs: Any) -> CartIQ:
    options: dict[str, Any] = {"api_key": "test-key", "market": "sg", "base_url": BASE}
    options.update(kwargs)
    return CartIQ(http_client=httpx.Client(transport=httpx.MockTransport(recorder)), **options)


def make_async(recorder: Recorder, **kwargs: Any) -> AsyncCartIQ:
    options: dict[str, Any] = {"api_key": "test-key", "market": "sg", "base_url": BASE}
    options.update(kwargs)
    return AsyncCartIQ(
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(recorder)), **options
    )


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("CARTIQ_API_KEY", "CARTIQ_MARKET", "CARTIQ_API_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[float]]:
    """Record retry waits instead of sleeping."""
    waits: list[float] = []

    async def fake_async_sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(client_module, "_sleep", waits.append)
    monkeypatch.setattr(client_module, "_async_sleep", fake_async_sleep)
    yield waits


def load_spec() -> dict[str, Any]:
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "spec" / "openapi.json"
    spec: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return spec


Handler = Callable[[httpx.Request], httpx.Response]
