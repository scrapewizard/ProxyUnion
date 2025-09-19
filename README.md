# ProxyUnion

ProxyUnion is a lightweight helper library that normalises the request syntax of a dozen popular proxy/scraper providers. It lets you describe what you need in a single, provider-agnostic vocabulary and converts that into concrete request payloads that can be sent with `requests`, `httpx`, or any other HTTP client.

## Highlighted providers

These services pair well with ProxyUnion because they balance performance, feature breadth, and ease of onboarding:

1. [ScraperAPI](https://www.scraperapi.com/?fp_ref=python_automation) – blazing-fast rotating proxies with optional JS rendering for complex targets.
2. [Scrape.do](https://scrape.do?fpr=python_automation) – dependable scraping API with clear analytics and attentive support.
3. [apilayer](https://apilayer.com?fpr=python_automation) – enterprise-grade infrastructure, flexible pricing tiers, and robust account management.
4. [ScrapingDog](https://www.scrapingdog.com/?deal=python_automation) – quick-start scraping with integrated browser automation to simplify experimentation.

ProxyUnion's helper utilities guide you through signing up, experimenting with real traffic, and measuring success so you can choose the perfect proxy stack for your projects.

## Other supported providers

ProxyUnion also speaks the language of the following services, with deeper integrations planned for future updates:

* [ScrapingBee](https://www.scrapingbee.com/)
* [ScrapingAnt](https://scrapingant.com/)
* [scrapestack](https://scrapestack.com/)
* [ZenRows](https://www.zenrows.com/)
* [Zyte API](https://www.zyte.com/zyte-api/)
* [Bright Data Web Unlocker](https://brightdata.com/products/web-unlocker)
* [Oxylabs Web Unblocker](https://oxylabs.io/products/web-unblocker)
* [Crawlbase (ProxyCrawl)](https://crawlbase.com/)
* [Decodo (Smartproxy)](https://smartproxy.com/)
* [WebScrapingAPI](https://www.webscrapingapi.com/)
* [Apify Proxy](https://apify.com/proxy)
* [HasData](https://hasdata.com/)

## Installation

```bash
pip install proxyunion
```

## Basic usage

```python
from proxyunion import ProxyUnionClient, execute_request

client = ProxyUnionClient()

spec = client.build_request(
    "scraperapi",
    url="https://example.com",
    api_key="YOUR_KEY",
    render=True,
    country="us",
)

result = execute_request(spec, timeout=10)
if result.ok:
    print("status", result.status_code)
else:
    print("request failed", result.error)
```

## Inspecting provider options

ProxyUnion ships structured metadata describing the normalised options each provider understands. Use :meth:`ProxyUnionClient.describe_provider` to review required credentials, optional flags, and notes about plan-specific features:

```python
from proxyunion import ProxyUnionClient

client = ProxyUnionClient()

metadata = client.describe_provider("scrapingbee")
api_key = metadata["api_key"]
print(api_key.required)  # True
print(sorted(metadata.keys()))  # All recognised normalised options
```

Each metadata entry is an :class:`~proxyunion.providers.OptionMetadata` instance containing the normalised option name, a ``required`` flag, optional ``allowed_values`` enumerations (when applicable), and plan-specific notes.

The ``execute_request`` helper forwards every field of the ``RequestSpec`` into ``requests`` (or a custom session object) and captures useful metadata such as status code, response headers, and request duration. This ensures that proxy providers which rely on HTTP proxy credentials continue to function without any extra ceremony.

## Credential configuration

Some helpers need real credentials to exercise live providers. Each built-in adapter now advertises whether an option is a credential and the environment variable that can be used to supply a default value. Set the following variables before invoking the comparison utilities:

| Provider | Environment variable |
| --- | --- |
| [ScraperAPI](https://www.scraperapi.com/?fp_ref=python_automation) | ``PROXYUNION_SCRAPERAPI_API_KEY`` |
| [Scrape.do](https://scrape.do?fpr=python_automation) | ``PROXYUNION_SCRAPE_DO_TOKEN`` |
| [ScrapingBee](https://www.scrapingbee.com/) | ``PROXYUNION_SCRAPINGBEE_API_KEY`` |
| [ScrapingAnt](https://scrapingant.com/) | ``PROXYUNION_SCRAPINGANT_API_KEY`` |
| [scrapestack](https://scrapestack.com/) | ``PROXYUNION_SCRAPESTACK_API_KEY`` |
| [ZenRows](https://www.zenrows.com/) | ``PROXYUNION_ZENROWS_API_KEY`` |
| [Zyte API](https://www.zyte.com/zyte-api/) | ``PROXYUNION_ZYTE_API_KEY`` |
| [Bright Data](https://brightdata.com/products/web-unlocker) | ``PROXYUNION_BRIGHTDATA_API_TOKEN`` |
| [Oxylabs](https://oxylabs.io/products/web-unblocker) | ``PROXYUNION_OXYLABS_USERNAME`` / ``PROXYUNION_OXYLABS_PASSWORD`` |
| [ScrapingDog](https://www.scrapingdog.com/?deal=python_automation) | ``PROXYUNION_SCRAPINGDOG_API_KEY`` |
| [Crawlbase](https://crawlbase.com/) | ``PROXYUNION_CRAWLBASE_TOKEN`` |
| [Decodo](https://smartproxy.com/) | ``PROXYUNION_DECODO_API_KEY`` |
| [WebScrapingAPI](https://www.webscrapingapi.com/) | ``PROXYUNION_WEBSCRAPINGAPI_API_KEY`` |
| [Apify Proxy](https://apify.com/proxy) | ``PROXYUNION_APIFY_PASSWORD`` |
| [HasData](https://hasdata.com/) | ``PROXYUNION_HASDATA_API_KEY`` |

The metadata can also be queried programmatically via ``ProxyUnionClient.describe_provider`` when you want to provide credentials from another source (for example a secrets manager).

## Comparing option combinations

The :mod:`proxyunion.testing` module contains utilities that help explore how a provider behaves under different settings. The :func:`proxyunion.testing.parameter_sweep` helper accepts a provider name, a target URL, and an iterable of option combinations. Each combination is merged with the shared target URL, translated into a concrete request using the provider metadata, executed, and timed.

```python
from itertools import product

from proxyunion.testing import parameter_sweep

base_options = {"api_key": "YOUR_KEY"}
render_flags = [True, False]
countries = ["us", "de"]

combinations = []
for render, country in product(render_flags, countries):
    options = dict(base_options)
    options.update({"render": render, "country": country})
    combinations.append(options)

report = parameter_sweep("scraperapi", "https://example.com", combinations, timeout=10)
for result in report.results:
    status = result.status_code if result.ok else result.error
    print(result.combination, status, f"{result.elapsed:.3f}s" if result.elapsed else "-")
```

Each entry in ``report.results`` includes the original combination, the ``RequestSpec`` used to execute it, the success flag, the HTTP status code when available, the measured latency, and any exception message. Aggregated helpers such as ``report.successful()`` and ``report.failed()`` make it easy to focus on the interesting subsets.

An accompanying CLI mirrors the Python helper and prints a formatted comparison table. Supply each combination as a JSON document:

```bash
proxyunion-parameter-sweep scraperapi https://example.com \
  -c '{"api_key": "YOUR_KEY", "render": true}' \
  -c '{"api_key": "YOUR_KEY", "render": false, "country": "de"}'
```

The CLI reports per-combination success, HTTP status codes, timings, and captured errors so you can visually compare behaviours.

## Comparing providers

Use :func:`proxyunion.testing.compare_providers` to iterate over every registered provider, execute a smoke test using the configured credentials, and rank the responses by success and latency:

```python
from proxyunion.testing import compare_providers

report = compare_providers("https://example.com")
for result in report.ranked():
    if not result.executed:
        print(result.provider, "skipped", result.missing_credentials)
        continue
    print(result.provider, result.status_code, f"{result.elapsed:.3f}s", result.score)
```

The comparison helper loads credentials from the environment variables listed above. You can override them by passing a ``credentials`` mapping or by supplying provider-specific options. Results expose the raw ``ExecutionResult`` metadata together with a convenience ``score`` and ``recommendation`` flag to aid in decision making.

An accompanying CLI mirrors the Python interface:

```bash
proxyunion-provider-comparison https://example.com \
  --provider scrapingbee --provider scraperapi
```

Successful providers are sorted by their score and the tool prints a short summary highlighting the fastest options.

## Why another wrapper?

Switching proxy vendors usually requires renaming dozens of parameters and changing authentication styles. ProxyUnion keeps your scraping code focused on business logic while it handles:

* mapping standard flags like `render`, `country`, `session`, `device`, `timeout`, and `screenshot` to the right parameter names;
* preparing headers or JSON payloads for providers that expect them instead of query parameters;
* explaining edge cases (for example, Oxylabs and Apify use real HTTP proxies instead of REST APIs).

## Extending

New providers can be added by subclassing `BaseProvider` and calling `client.register_provider()`.
