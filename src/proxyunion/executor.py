"""Runtime helpers for executing :class:`~proxyunion.models.RequestSpec` objects."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Protocol

try:  # pragma: no cover - runtime import guard
    import requests as _REQUESTS
except ImportError:  # pragma: no cover - environments without requests installed
    _REQUESTS = None

from .models import RequestSpec


class SupportsRequest(Protocol):
    """Protocol describing the ``request`` method used by HTTP clients."""

    def request(self, *args: Any, **kwargs: Any) -> Any:  # pragma: no cover - typing helper
        """Execute an HTTP request and return a response-like object."""


@dataclass(frozen=True)
class ExecutionResult:
    """Structured representation of a request execution."""

    ok: bool
    elapsed: float
    status_code: Optional[int] = None
    reason: Optional[str] = None
    headers: Mapping[str, str] = field(default_factory=dict)
    url: Optional[str] = None
    content: Optional[bytes] = None
    error: Optional[str] = None


def _normalise_payload(payload: Optional[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    """Return a shallow copy of *payload* or ``None`` when it's empty."""

    if not payload:
        return None
    return dict(payload)


def execute_request(
    spec: RequestSpec,
    *,
    timeout: Optional[float] = None,
    session: Optional[SupportsRequest] = None,
) -> ExecutionResult:
    """Execute *spec* with ``requests`` and capture the resulting metadata."""

    client = session or _REQUESTS
    if client is None:
        raise RuntimeError(
            "No HTTP client available. Install 'requests' or pass a session with a 'request' method."
        )
    start = time.perf_counter()

    try:
        response = client.request(
            method=spec.method,
            url=spec.url,
            params=_normalise_payload(spec.params),
            headers=_normalise_payload(spec.headers),
            data=spec.data,
            json=spec.json,
            auth=spec.auth,
            proxies=spec.proxies,
            timeout=timeout,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return ExecutionResult(ok=False, elapsed=elapsed, error=str(exc))

    elapsed = time.perf_counter() - start
    return ExecutionResult(
        ok=True,
        elapsed=elapsed,
        status_code=response.status_code,
        reason=response.reason,
        headers=dict(response.headers),
        url=response.url,
        content=response.content,
    )


__all__ = ["ExecutionResult", "execute_request"]
