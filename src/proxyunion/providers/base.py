"""Common provider infrastructure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Tuple

from ..models import NormalizedOptions, RequestSpec


@dataclass(frozen=True)
class OptionMetadata:
    """Description of a normalized option supported by a provider."""

    name: str
    required: bool = False
    allowed_values: Tuple[Any, ...] | None = None
    plan_notes: str | None = None
    is_credential: bool = False
    environment_key: str | None = None


class ProviderError(ValueError):
    """Raised when a request cannot be generated for a provider."""


class BaseProvider(ABC):
    """All provider adapters inherit from this class."""

    #: Provider identifier used by :class:`ProxyUnionClient`.
    name: str

    #: Structured description of the normalized options recognised by the
    #: provider.  Sub-classes populate the tuple with
    #: :class:`OptionMetadata` instances.
    option_metadata: Tuple[OptionMetadata, ...] = ()

    @abstractmethod
    def build_request(self, options: NormalizedOptions) -> RequestSpec:
        """Translate *options* into a :class:`RequestSpec`."""

    def describe_options(self) -> Dict[str, OptionMetadata]:
        """Return structured descriptions of the provider's options.

        The return value is a mapping keyed by normalized option name.  Each
        value contains :class:`OptionMetadata` describing whether the option is
        required, enumerates known allowed values (when available), and notes
        about plan restrictions.
        """

        return {meta.name: meta for meta in self.option_metadata}

    def _require(self, options: Mapping[str, Any], key: str, *, alias: str | None = None) -> Any:
        value = options.get(key)
        if value in (None, ""):
            raise ProviderError(f"Missing required option '{alias or key}' for {self.name}")
        return value

    def _bool_to_flag(self, value: Any) -> Any:
        if isinstance(value, bool):
            return str(value).lower()
        return value
