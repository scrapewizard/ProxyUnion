"""Built-in provider implementations."""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
import json
from typing import Any, Callable, Dict, Optional

from .base import BaseProvider, OptionMetadata, ProviderError
from ..models import RequestSpec

__all__ = [
    "BaseProvider",
    "ProviderError",
    "OptionMetadata",
    "ScraperAPIProvider",
    "ScrapeDoProvider",
    "ScrapingBeeProvider",
    "ScrapingAntProvider",
    "ScrapeStackProvider",
    "ZenRowsProvider",
    "ZyteProvider",
    "BrightDataProvider",
    "OxylabsProvider",
    "ScrapingDogProvider",
    "CrawlbaseProvider",
    "DecodoProvider",
    "WebScrapingAPIProvider",
    "ApifyProxyProvider",
    "HasDataProvider",
]


def _flag(value: Any) -> Any:
    """Convert boolean values to the lowercase strings expected by many APIs."""

    if isinstance(value, bool):
        return str(value).lower()
    return value


def _assign(
    mapping: MutableMapping[str, Any],
    options: Mapping[str, Any],
    normalized_key: str,
    provider_key: Optional[str] = None,
    *,
    transform: Optional[Callable[[Any], Any]] = None,
) -> None:
    value = options.get(normalized_key)
    if value is None:
        return
    if transform is not None:
        value = transform(value)
    mapping[provider_key or normalized_key] = value


def _jsonify(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value


def _cookie_string(value: Any) -> Any:
    if isinstance(value, Mapping):
        return "; ".join(f"{k}={v}" for k, v in value.items())
    return value


class ScraperAPIProvider(BaseProvider):
    name = "scraperapi"
    base_url = "http://api.scraperapi.com/"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_SCRAPERAPI_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("premium", allowed_values=(True, False), plan_notes="Premium proxy pool"),
        OptionMetadata("country"),
        OptionMetadata("device"),
        OptionMetadata("session"),
        OptionMetadata("autoparse", allowed_values=(True, False)),
        OptionMetadata("retry_404", allowed_values=(True, False)),
        OptionMetadata("follow_redirects", allowed_values=(True, False)),
        OptionMetadata("binary_target", allowed_values=(True, False)),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"api_key": api_key, "url": target}
        _assign(params, options, "render", transform=_flag)
        _assign(params, options, "premium", transform=_flag)
        _assign(params, options, "country", "country_code")
        _assign(params, options, "device", "device_type")
        _assign(params, options, "session")
        _assign(params, options, "autoparse", transform=_flag)
        _assign(params, options, "retry_404", transform=_flag)
        _assign(params, options, "follow_redirects", "follow_redirect", transform=_flag)
        _assign(params, options, "binary_target", transform=_flag)

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class ScrapeDoProvider(BaseProvider):
    name = "scrape_do"
    base_url = "https://api.scrape.do/"
    option_metadata = (
        OptionMetadata(
            "token",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_SCRAPE_DO_TOKEN",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("premium", allowed_values=(True, False), plan_notes="Requires Super plan"),
        OptionMetadata("country"),
        OptionMetadata("region"),
        OptionMetadata("session"),
        OptionMetadata("custom_headers"),
        OptionMetadata("extra_headers"),
        OptionMetadata("forward_headers", allowed_values=(True, False)),
        OptionMetadata("cookies"),
        OptionMetadata("timeout"),
        OptionMetadata("retry_timeout"),
        OptionMetadata("disable_retry", allowed_values=(True, False)),
        OptionMetadata("follow_redirects", allowed_values=(True, False)),
        OptionMetadata("device"),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("wait_until"),
        OptionMetadata("wait_time"),
        OptionMetadata("wait_selector"),
        OptionMetadata("viewport_width"),
        OptionMetadata("viewport_height"),
        OptionMetadata("block_resources", allowed_values=(True, False)),
        OptionMetadata("screenshot", allowed_values=(True, False)),
        OptionMetadata("screenshot_full_page", allowed_values=(True, False)),
        OptionMetadata("webhook"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        token = self._require(options, "token")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"token": token, "url": target}
        _assign(params, options, "premium", "super", transform=_flag)
        _assign(params, options, "country", "geoCode")
        _assign(params, options, "region", "regionalGeoCode")
        _assign(params, options, "session", "sessionId")
        _assign(params, options, "custom_headers", "customHeaders", transform=_jsonify)
        _assign(params, options, "extra_headers", "extraHeaders", transform=_jsonify)
        _assign(params, options, "forward_headers", "forwardHeaders", transform=_flag)
        _assign(params, options, "cookies", "setCookies", transform=_cookie_string)
        _assign(params, options, "timeout")
        _assign(params, options, "retry_timeout", "retryTimeout")
        _assign(params, options, "disable_retry", "disableRetry", transform=_flag)
        follow_redirects = options.get("follow_redirects")
        if follow_redirects is False:
            params["disableRedirection"] = True
        _assign(params, options, "device")
        _assign(params, options, "render", transform=_flag)
        _assign(params, options, "wait_until", "waitUntil")
        _assign(params, options, "wait_time", "customWait")
        _assign(params, options, "wait_selector", "waitSelector")
        _assign(params, options, "viewport_width", "width")
        _assign(params, options, "viewport_height", "height")
        _assign(params, options, "block_resources", "blockResources", transform=_flag)
        _assign(params, options, "screenshot", "screenShot", transform=_flag)
        _assign(params, options, "screenshot_full_page", "fullScreenShot", transform=_flag)
        _assign(params, options, "webhook", "callback")

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class ScrapingBeeProvider(BaseProvider):
    name = "scrapingbee"
    base_url = "https://app.scrapingbee.com/api/v1/"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_SCRAPINGBEE_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("block_resources", allowed_values=(True, False)),
        OptionMetadata("block_ads", allowed_values=(True, False)),
        OptionMetadata("cookies"),
        OptionMetadata("country"),
        OptionMetadata("device"),
        OptionMetadata("json_response", allowed_values=(True, False)),
        OptionMetadata("premium_proxy", allowed_values=(True, False), plan_notes="Premium proxy pool"),
        OptionMetadata("stealth", allowed_values=(True, False), plan_notes="Stealth proxy add-on"),
        OptionMetadata("timeout"),
        OptionMetadata("wait_time"),
        OptionMetadata("wait_until"),
        OptionMetadata("wait_selector"),
        OptionMetadata("viewport_height"),
        OptionMetadata("viewport_width"),
        OptionMetadata("forward_headers", allowed_values=(True, False)),
        OptionMetadata("forward_headers_pure", allowed_values=(True, False)),
        OptionMetadata("return_markdown", allowed_values=(True, False)),
        OptionMetadata("return_source", allowed_values=(True, False)),
        OptionMetadata("return_text", allowed_values=(True, False)),
        OptionMetadata("screenshot", allowed_values=(True, False)),
        OptionMetadata("screenshot_full_page", allowed_values=(True, False)),
        OptionMetadata("screenshot_selector"),
        OptionMetadata("session"),
        OptionMetadata("ai_query"),
        OptionMetadata("ai_selector"),
        OptionMetadata("scraping_config"),
        OptionMetadata("ai_extract_rules"),
        OptionMetadata("extract_rules"),
        OptionMetadata("js_scenario"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"api_key": api_key, "url": target}
        _assign(params, options, "render", "render_js", transform=_flag)
        _assign(params, options, "block_resources", transform=_flag)
        _assign(params, options, "block_ads", transform=_flag)
        _assign(params, options, "cookies", transform=_cookie_string)
        _assign(params, options, "country", "country_code")
        _assign(params, options, "device")
        _assign(params, options, "json_response", transform=_flag)
        _assign(params, options, "premium_proxy", transform=_flag)
        _assign(params, options, "stealth", "stealth_proxy", transform=_flag)
        _assign(params, options, "timeout")
        _assign(params, options, "wait_time", "wait")
        _assign(params, options, "wait_until", "wait_browser")
        _assign(params, options, "wait_selector", "wait_for")
        _assign(params, options, "viewport_height", "window_height")
        _assign(params, options, "viewport_width", "window_width")
        _assign(params, options, "forward_headers", transform=_flag)
        _assign(params, options, "forward_headers_pure", transform=_flag)
        _assign(params, options, "return_markdown", "return_page_markdown", transform=_flag)
        _assign(params, options, "return_source", "return_page_source", transform=_flag)
        _assign(params, options, "return_text", "return_page_text", transform=_flag)
        _assign(params, options, "screenshot", transform=_flag)
        _assign(params, options, "screenshot_full_page", transform=_flag)
        _assign(params, options, "screenshot_selector")
        _assign(params, options, "session", "session_id")
        _assign(params, options, "ai_query")
        _assign(params, options, "ai_selector")
        _assign(params, options, "scraping_config")

        ai_rules = options.get("ai_extract_rules")
        if ai_rules is not None:
            params["ai_extract_rules"] = _jsonify(ai_rules)
        extract_rules = options.get("extract_rules")
        if extract_rules is not None:
            params["extract_rules"] = _jsonify(extract_rules)
        js_scenario = options.get("js_scenario")
        if js_scenario is not None:
            params["js_scenario"] = _jsonify(js_scenario)

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class ScrapingAntProvider(BaseProvider):
    name = "scrapingant"
    base_url = "https://api.scrapingant.com/v2/general"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            plan_notes="Send as x-api-key header",
            is_credential=True,
            environment_key="PROXYUNION_SCRAPINGANT_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("wait_selector"),
        OptionMetadata("wait_time"),
        OptionMetadata("headers"),
        OptionMetadata("cookies"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key", alias="x-api-key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"x-api-key": api_key, "url": target}
        _assign(params, options, "render", transform=_flag)
        _assign(params, options, "wait_selector")
        _assign(params, options, "wait_time", "wait")

        headers = dict(options.get("headers", {}))
        cookies = options.get("cookies")
        if cookies is not None:
            headers.setdefault("Cookie", _cookie_string(cookies))

        return RequestSpec(
            method=options.get("method", "GET"),
            url=self.base_url,
            params=params,
            headers=headers,
        )


class ScrapeStackProvider(BaseProvider):
    name = "scrapestack"
    base_url = "http://api.scrapestack.com/scrape"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            plan_notes="Pass as access_key",
            is_credential=True,
            environment_key="PROXYUNION_SCRAPESTACK_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("forward_headers", allowed_values=(True, False)),
        OptionMetadata("country"),
        OptionMetadata("premium_proxy", allowed_values=(True, False), plan_notes="Premium proxy pool"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        access_key = self._require(options, "api_key", alias="access_key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"access_key": access_key, "url": target}
        _assign(params, options, "render", "render_js", transform=_flag)
        _assign(params, options, "forward_headers", "keep_headers", transform=_flag)
        _assign(params, options, "country", "proxy_location")
        _assign(params, options, "premium_proxy", transform=_flag)

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class ZenRowsProvider(BaseProvider):
    name = "zenrows"
    base_url = "https://api.zenrows.com/v1/"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            plan_notes="Send as apikey query parameter",
            is_credential=True,
            environment_key="PROXYUNION_ZENROWS_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("country"),
        OptionMetadata("session"),
        OptionMetadata("wait_time"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key", alias="apikey")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"apikey": api_key, "url": target}
        _assign(params, options, "render", "js_render", transform=_flag)
        _assign(params, options, "country")
        _assign(params, options, "session", "session_id")
        _assign(params, options, "wait_time", "wait")

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class ZyteProvider(BaseProvider):
    name = "zyte"
    base_url = "https://api.zyte.com/v1/extract"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_ZYTE_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("http_response_body", allowed_values=(True, False)),
        OptionMetadata("browser_html", allowed_values=(True, False)),
        OptionMetadata("include_iframes", allowed_values=(True, False)),
        OptionMetadata("screenshot", allowed_values=(True, False)),
        OptionMetadata("wait_time"),
        OptionMetadata("cookies"),
        OptionMetadata("headers"),
        OptionMetadata("extractors"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        payload: Dict[str, Any] = {"url": target}
        _assign(payload, options, "http_response_body", "httpResponseBody", transform=_flag)
        _assign(payload, options, "browser_html", "browserHtml", transform=_flag)
        _assign(payload, options, "include_iframes", "includeIframes", transform=_flag)
        _assign(payload, options, "screenshot", transform=_flag)
        _assign(payload, options, "wait_time", "waitFor")
        _assign(payload, options, "cookies")
        _assign(payload, options, "headers")

        extractors = options.get("extractors")
        if extractors is not None:
            payload.update(extractors)

        auth = (api_key, "")
        return RequestSpec(
            method="POST",
            url=self.base_url,
            json=payload,
            auth=auth,
        )


class BrightDataProvider(BaseProvider):
    name = "brightdata"
    base_url = "https://api.brightdata.com/request"
    option_metadata = (
        OptionMetadata(
            "api_token",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_BRIGHTDATA_API_TOKEN",
        ),
        OptionMetadata("zone", required=True),
        OptionMetadata("url", required=True),
        OptionMetadata("format"),
        OptionMetadata("headers"),
        OptionMetadata("cookies"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_token = self._require(options, "api_token")
        zone = self._require(options, "zone")
        target = self._require(options, "url")

        payload: Dict[str, Any] = {"zone": zone, "url": target}
        _assign(payload, options, "format")
        _assign(payload, options, "headers")
        _assign(payload, options, "cookies")

        headers = {"Authorization": f"Bearer {api_token}"}

        return RequestSpec(method="POST", url=self.base_url, json=payload, headers=headers)


class OxylabsProvider(BaseProvider):
    name = "oxylabs"
    proxy_host = "http://unblock.oxylabs.io:60000"
    option_metadata = (
        OptionMetadata(
            "username",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_OXYLABS_USERNAME",
        ),
        OptionMetadata(
            "password",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_OXYLABS_PASSWORD",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("geo_location"),
        OptionMetadata("session"),
        OptionMetadata("render_mode"),
        OptionMetadata("browser_instructions"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        username = self._require(options, "username")
        password = self._require(options, "password")
        target = self._require(options, "url")

        headers: Dict[str, str] = {}
        _assign(headers, options, "geo_location", "X-Oxylabs-Geo-Location")
        _assign(headers, options, "session", "X-Oxylabs-Session-Id")
        _assign(headers, options, "render_mode", "X-Oxylabs-Render")
        _assign(headers, options, "browser_instructions", "X-Oxylabs-Browser-Instructions")

        proxies = {
            "http": self.proxy_host,
            "https": self.proxy_host,
        }
        auth = (username, password)
        return RequestSpec(
            method=options.get("method", "GET"),
            url=target,
            headers=headers,
            auth=auth,
            proxies=proxies,
            notes="Send request through Oxylabs proxy",
        )


class ScrapingDogProvider(BaseProvider):
    name = "scrapingdog"
    base_url = "https://api.scrapingdog.com/scrape"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_SCRAPINGDOG_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("country"),
        OptionMetadata("device"),
        OptionMetadata("timeout"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"api_key": api_key, "url": target}
        _assign(params, options, "render", "dynamic", transform=_flag)
        _assign(params, options, "country")
        _assign(params, options, "device")
        _assign(params, options, "timeout")

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class CrawlbaseProvider(BaseProvider):
    name = "crawlbase"
    base_url = "https://api.proxycrawl.com/scraper"
    option_metadata = (
        OptionMetadata(
            "token",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_CRAWLBASE_TOKEN",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("country"),
        OptionMetadata("javascript", allowed_values=(True, False)),
        OptionMetadata("premium", allowed_values=(True, False), plan_notes="Premium proxy pool"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        token = self._require(options, "token")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"token": token, "url": target}
        _assign(params, options, "country")
        _assign(params, options, "javascript", transform=_flag)
        _assign(params, options, "premium", transform=_flag)

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params)


class DecodoProvider(BaseProvider):
    name = "decodo"
    base_url = "https://scraper-api.decodo.com/v2/scrape"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_DECODO_API_KEY",
        ),
        OptionMetadata("url", plan_notes="Required if 'query' is not provided"),
        OptionMetadata("query", plan_notes="Required if 'url' is not provided"),
        OptionMetadata("target"),
        OptionMetadata("render_mode"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = options.get("url")
        query = options.get("query")
        if not target and not query:
            raise ProviderError("Decodo requires either 'url' or 'query'")

        params: Dict[str, Any] = {}
        if target:
            params["url"] = target
        if query:
            params["query"] = query
        _assign(params, options, "target")

        headers = {"X-API-Key": api_key}
        _assign(headers, options, "render_mode", "X-Decodo-Headless")

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params, headers=headers)


class WebScrapingAPIProvider(BaseProvider):
    name = "webscrapingapi"
    base_url = "https://api.webscrapingapi.com/v1"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_WEBSCRAPINGAPI_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("render", allowed_values=(True, False)),
        OptionMetadata("device"),
        OptionMetadata("country"),
        OptionMetadata("cookies"),
        OptionMetadata("headers"),
        OptionMetadata("timeout"),
        OptionMetadata("autoparse", allowed_values=(True, False)),
        OptionMetadata("endpoint", allowed_values=("core", "browser"), plan_notes="Selects between v1 and v2 endpoints"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        params: Dict[str, Any] = {"api_key": api_key, "url": target}
        _assign(params, options, "render", transform=_flag)
        _assign(params, options, "device")
        _assign(params, options, "country")
        _assign(params, options, "cookies", transform=_cookie_string)
        _assign(params, options, "headers")
        _assign(params, options, "timeout")
        _assign(params, options, "autoparse", transform=_flag)

        if options.get("endpoint") == "browser":
            url = "https://api.webscrapingapi.com/v2"
        else:
            url = self.base_url

        return RequestSpec(method=options.get("method", "GET"), url=url, params=params)


class ApifyProxyProvider(BaseProvider):
    name = "apify"
    proxy_host = "http://proxy.apify.com:8000"
    option_metadata = (
        OptionMetadata(
            "password",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_APIFY_PASSWORD",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("groups", plan_notes="Defaults to 'auto'"),
        OptionMetadata("session"),
        OptionMetadata("country"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        password = self._require(options, "password")
        groups = options.get("groups", "auto")
        session = options.get("session")
        country = options.get("country")
        username_parts = [groups]
        if country:
            username_parts.append(f"country-{country.upper()}")
        if session:
            username_parts.append(f"session-{session}")
        username = ",".join(username_parts)

        proxies = {
            "http": self.proxy_host,
            "https": self.proxy_host,
        }
        auth = (username, password)
        return RequestSpec(
            method=options.get("method", "GET"),
            url=self._require(options, "url"),
            proxies=proxies,
            auth=auth,
            notes="Encode options in proxy username for Apify",
        )


class HasDataProvider(BaseProvider):
    name = "hasdata"
    base_url = "https://api.hasdata.com/v1/scrape"
    option_metadata = (
        OptionMetadata(
            "api_key",
            required=True,
            is_credential=True,
            environment_key="PROXYUNION_HASDATA_API_KEY",
        ),
        OptionMetadata("url", required=True),
        OptionMetadata("output_format"),
        OptionMetadata("screenshot", allowed_values=(True, False)),
        OptionMetadata("extract_links", allowed_values=(True, False)),
        OptionMetadata("extract_emails", allowed_values=(True, False)),
        OptionMetadata("timeout"),
    )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")

        headers = {"X-API-Key": api_key}
        params: Dict[str, Any] = {"url": target}
        _assign(params, options, "output_format", "outputFormat")
        _assign(params, options, "screenshot", transform=_flag)
        _assign(params, options, "extract_links", "extractLinks", transform=_flag)
        _assign(params, options, "extract_emails", "extractEmails", transform=_flag)
        _assign(params, options, "timeout")

        return RequestSpec(method=options.get("method", "GET"), url=self.base_url, params=params, headers=headers)
