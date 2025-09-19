"""Primary entry point for consumers of the library."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Sequence

from .models import RequestSpec
from .providers import (
    ApifyProxyProvider,
    BaseProvider,
    BrightDataProvider,
    CrawlbaseProvider,
    DecodoProvider,
    HasDataProvider,
    OptionMetadata,
    OxylabsProvider,
    ProviderError,
    ScrapeDoProvider,
    ScrapeStackProvider,
    ScrapingAntProvider,
    ScrapingBeeProvider,
    ScrapingDogProvider,
    ScraperAPIProvider,
    WebScrapingAPIProvider,
    ZenRowsProvider,
    ZyteProvider,
)


class ProxyUnionClient:
    """Generate provider-specific request payloads from normalised options."""

    def __init__(self, providers: Sequence[BaseProvider] | None = None) -> None:
        if providers is None:
            providers = self._default_providers()
        self._providers: Dict[str, BaseProvider] = {}
        for provider in providers:
            self.register_provider(provider)

    def _default_providers(self) -> Sequence[BaseProvider]:
        return [
            ScraperAPIProvider(),
            ScrapeDoProvider(),
            ScrapingBeeProvider(),
            ScrapingAntProvider(),
            ScrapeStackProvider(),
            ZenRowsProvider(),
            ZyteProvider(),
            BrightDataProvider(),
            OxylabsProvider(),
            ScrapingDogProvider(),
            CrawlbaseProvider(),
            DecodoProvider(),
            WebScrapingAPIProvider(),
            ApifyProxyProvider(),
            HasDataProvider(),
        ]

    def register_provider(self, provider: BaseProvider) -> None:
        if provider.name in self._providers:
            raise ValueError(f"Provider '{provider.name}' already registered")
        self._providers[provider.name] = provider

    def available_providers(self) -> Iterable[str]:
        return self._providers.keys()

    def describe_provider(self, provider: str | BaseProvider) -> Mapping[str, OptionMetadata]:
        """Return metadata about the options accepted by *provider*.

        The metadata is the structured mapping returned by the provider's
        :meth:`~proxyunion.providers.base.BaseProvider.describe_options`
        implementation.
        """

        adapter = self._resolve(provider)
        return adapter.describe_options()

    def build_request(
        self,
        provider: str | BaseProvider,
        *,
        url: str | None = None,
        options: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> RequestSpec:
        adapter = self._resolve(provider)
        merged: Dict[str, Any] = {}
        if options:
            merged.update(dict(options))
        merged.update(kwargs)
        if url is not None:
            merged.setdefault("url", url)
        return adapter.build_request(merged)

    def _resolve(self, provider: str | BaseProvider) -> BaseProvider:
        if isinstance(provider, BaseProvider):
            return provider
        try:
            return self._providers[provider]
        except KeyError as exc:  # pragma: no cover - defensive guard
            raise ProviderError(f"Unknown provider '{provider}'") from exc

    def __contains__(self, name: str) -> bool:
        return name in self._providers

    def __getitem__(self, name: str) -> BaseProvider:
        return self._providers[name]


__all__ = ["ProxyUnionClient", "ProviderError", "RequestSpec"]
