import pytest

from proxyunion import ProxyUnionClient, ProviderError


@pytest.fixture(scope="module")
def client() -> ProxyUnionClient:
    return ProxyUnionClient()


def test_scraperapi_mapping(client: ProxyUnionClient) -> None:
    spec = client.build_request(
        "scraperapi",
        url="https://example.com",
        api_key="KEY",
        render=True,
        country="us",
        device="mobile",
        follow_redirects=False,
    )

    assert spec.url == "http://api.scraperapi.com/"
    assert spec.method == "GET"
    assert spec.params["api_key"] == "KEY"
    assert spec.params["url"] == "https://example.com"
    assert spec.params["render"] == "true"
    assert spec.params["country_code"] == "us"
    assert spec.params["device_type"] == "mobile"
    assert spec.params["follow_redirect"] == "false"


def test_scrape_do_booleans_and_waits(client: ProxyUnionClient) -> None:
    spec = client.build_request(
        "scrape_do",
        url="https://example.com",
        token="TOKEN",
        premium=True,
        forward_headers=True,
        follow_redirects=False,
        wait_time=1500,
        wait_selector="#ready",
        screenshot=True,
    )

    assert spec.url == "https://api.scrape.do/"
    assert spec.params["super"] == "true"
    assert spec.params["forwardHeaders"] == "true"
    assert spec.params["disableRedirection"] is True
    assert spec.params["customWait"] == 1500
    assert spec.params["waitSelector"] == "#ready"
    assert spec.params["screenShot"] == "true"


def test_scrapingbee_ai_options(client: ProxyUnionClient) -> None:
    spec = client.build_request(
        "scrapingbee",
        url="https://example.com",
        api_key="BEE",
        render=False,
        ai_query="extract",
        ai_extract_rules={"title": "h1"},
        screenshot_full_page=True,
    )

    assert spec.params["render_js"] == "false"
    assert spec.params["ai_query"] == "extract"
    assert spec.params["ai_extract_rules"] == '{"title": "h1"}'
    assert spec.params["screenshot_full_page"] == "true"


def test_proxy_based_providers(client: ProxyUnionClient) -> None:
    oxylabs_spec = client.build_request(
        "oxylabs",
        url="https://example.com",
        username="user",
        password="pass",
        geo_location="us",
    )
    assert oxylabs_spec.proxies == {
        "http": "http://unblock.oxylabs.io:60000",
        "https": "http://unblock.oxylabs.io:60000",
    }
    assert oxylabs_spec.auth == ("user", "pass")
    assert oxylabs_spec.headers["X-Oxylabs-Geo-Location"] == "us"

    apify_spec = client.build_request(
        "apify",
        url="https://example.com",
        password="secret",
        country="us",
        session="abc",
    )
    assert apify_spec.proxies["http"].endswith("proxy.apify.com:8000")
    assert apify_spec.auth[1] == "secret"
    assert apify_spec.auth[0] == "auto,country-US,session-abc"


def test_brightdata_authorization_header(client: ProxyUnionClient) -> None:
    spec = client.build_request(
        "brightdata",
        api_token="TOKEN",
        zone="ZONE",
        url="https://example.com",
    )

    assert spec.headers["Authorization"] == "Bearer TOKEN"


def test_decodo_requires_url_or_query(client: ProxyUnionClient) -> None:
    with pytest.raises(ProviderError):
        client.build_request("decodo", api_key="KEY")

    spec = client.build_request(
        "decodo",
        api_key="KEY",
        url="https://example.com",
        render_mode="png",
    )
    assert spec.headers["X-API-Key"] == "KEY"
    assert spec.headers["X-Decodo-Headless"] == "png"
    assert "X-Decodo-Headless" not in spec.params


def test_webscrapingapi_endpoint_switch(client: ProxyUnionClient) -> None:
    core_spec = client.build_request(
        "webscrapingapi",
        api_key="KEY",
        url="https://example.com",
    )
    assert core_spec.url == "https://api.webscrapingapi.com/v1"

    browser_spec = client.build_request(
        "webscrapingapi",
        api_key="KEY",
        url="https://example.com",
        endpoint="browser",
    )
    assert browser_spec.url == "https://api.webscrapingapi.com/v2"


def test_metadata_exposes_required_credentials(client: ProxyUnionClient) -> None:
    metadata = client.describe_provider("scraperapi")

    assert metadata["api_key"].required is True
    assert metadata["url"].required is True
    assert metadata["render"].required is False
    assert metadata["render"].allowed_values == (True, False)


def test_metadata_reports_optional_plan_features(client: ProxyUnionClient) -> None:
    metadata = client.describe_provider("scrape_do")

    assert metadata["token"].required is True
    assert metadata["premium"].required is False
    assert metadata["premium"].allowed_values == (True, False)
    assert "Super" in (metadata["premium"].plan_notes or "")


def test_metadata_includes_credential_hints(client: ProxyUnionClient) -> None:
    metadata = client.describe_provider("scraperapi")

    assert metadata["api_key"].is_credential is True
    assert metadata["api_key"].environment_key == "PROXYUNION_SCRAPERAPI_API_KEY"
    assert metadata["render"].is_credential is False
