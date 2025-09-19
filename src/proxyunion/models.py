"""Common models used across ProxyUnion."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, MutableMapping, Optional


@dataclass
class RequestSpec:
    """Description of an outgoing HTTP request.

    The structure mirrors the keyword arguments accepted by most popular HTTP
    client libraries (``requests``, ``httpx``) which makes it trivial to plug
    the generated payload straight into production code.
    """

    method: str
    url: str
    params: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    data: Optional[Any] = None
    json: Optional[Any] = None
    auth: Optional[Any] = None
    proxies: Optional[Mapping[str, str]] = None
    notes: Optional[str] = None

    def apply_defaults(self, defaults: Optional[MutableMapping[str, Any]] = None) -> None:
        """Mutate *defaults* with the non-empty fields of the spec.

        This is a helper for situations where the caller wants to start from a
        base dictionary of request arguments, merge the spec, and then pass the
        result to an HTTP client.  The method mutates the mapping in-place to
        avoid unnecessary copies when dealing with large payloads.
        """

        if defaults is None:
            return

        defaults.setdefault("method", self.method)
        defaults.setdefault("url", self.url)
        if self.params:
            defaults.setdefault("params", {}).update(self.params)
        if self.headers:
            defaults.setdefault("headers", {}).update(self.headers)
        if self.data is not None:
            defaults.setdefault("data", self.data)
        if self.json is not None:
            defaults.setdefault("json", self.json)
        if self.auth is not None:
            defaults.setdefault("auth", self.auth)
        if self.proxies is not None:
            defaults.setdefault("proxies", self.proxies)
        if self.notes:
            defaults.setdefault("notes", self.notes)


NormalizedOptions = Mapping[str, Any]
