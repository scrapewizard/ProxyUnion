from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict

import pytest

from proxyunion import RequestSpec, execute_request


class DummyResponse:
    def __init__(self, **kwargs: Any) -> None:
        self.__dict__.update(kwargs)


def make_spec(**overrides: Any) -> RequestSpec:
    payload: Dict[str, Any] = {
        "method": "GET",
        "url": "https://example.com",
        "params": {"foo": "bar"},
        "headers": {"X-Test": "1"},
        "data": b"payload",
        "json": None,
        "auth": ("user", "pass"),
        "proxies": {"http": "http://proxy"},
    }
    payload.update(overrides)
    return RequestSpec(**payload)


def test_execute_request_forwards_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_request(**kwargs: Any) -> DummyResponse:
        captured.update(kwargs)
        return DummyResponse(
            status_code=201,
            reason="CREATED",
            headers={"X": "1"},
            url="https://example.com/result",
            content=b"ok",
        )

    monkeypatch.setattr("proxyunion.executor._REQUESTS", SimpleNamespace(request=fake_request))

    spec = make_spec()
    result = execute_request(spec, timeout=5)

    assert captured == {
        "method": "GET",
        "url": "https://example.com",
        "params": {"foo": "bar"},
        "headers": {"X-Test": "1"},
        "data": b"payload",
        "json": None,
        "auth": ("user", "pass"),
        "proxies": {"http": "http://proxy"},
        "timeout": 5,
    }

    assert result.ok is True
    assert result.status_code == 201
    assert result.reason == "CREATED"
    assert result.headers == {"X": "1"}
    assert result.url == "https://example.com/result"
    assert result.content == b"ok"


def test_execute_request_measures_elapsed(monkeypatch: pytest.MonkeyPatch) -> None:
    perf_calls = iter([10.0, 11.5])

    def fake_perf_counter() -> float:
        return next(perf_calls)

    def fake_request(**kwargs: Any) -> DummyResponse:
        return DummyResponse(
            status_code=200,
            reason="OK",
            headers={},
            url="https://example.com",
            content=b"",
        )

    monkeypatch.setattr("proxyunion.executor.time.perf_counter", fake_perf_counter)
    monkeypatch.setattr("proxyunion.executor._REQUESTS", SimpleNamespace(request=fake_request))

    result = execute_request(make_spec())
    assert result.elapsed == pytest.approx(1.5)


def test_execute_request_normalises_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    class Boom(RuntimeError):
        pass

    def fake_request(**kwargs: Any) -> DummyResponse:
        raise Boom("nope")

    monkeypatch.setattr("proxyunion.executor._REQUESTS", SimpleNamespace(request=fake_request))
    perf_calls = iter([1.0, 2.25])
    monkeypatch.setattr("proxyunion.executor.time.perf_counter", lambda: next(perf_calls))

    result = execute_request(make_spec())

    assert result.ok is False
    assert result.error == "nope"
    assert result.status_code is None
    assert result.elapsed == pytest.approx(1.25)


def test_execute_request_requires_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("proxyunion.executor._REQUESTS", None)

    with pytest.raises(RuntimeError):
        execute_request(make_spec())
