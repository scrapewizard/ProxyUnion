from __future__ import annotations

from typing import Any, Mapping

from proxyunion import ProxyUnionClient
from proxyunion.executor import ExecutionResult
from proxyunion.models import RequestSpec
from proxyunion.providers import BaseProvider, OptionMetadata
from proxyunion.testing import compare_providers


class _BaseStubProvider(BaseProvider):
    def __init__(self, name: str, env_key: str) -> None:
        self.name = name
        self.option_metadata = (
            OptionMetadata(
                "api_key",
                required=True,
                is_credential=True,
                environment_key=env_key,
            ),
        )

    def build_request(self, options: Mapping[str, Any]) -> RequestSpec:
        api_key = self._require(options, "api_key")
        target = self._require(options, "url")
        headers = {"X-Provider": self.name, "X-Token": api_key}
        return RequestSpec(method="GET", url=target, headers=headers)


class FastStubProvider(_BaseStubProvider):
    def __init__(self) -> None:
        super().__init__("fast", "FAST_TOKEN")


class SlowStubProvider(_BaseStubProvider):
    def __init__(self) -> None:
        super().__init__("slow", "SLOW_TOKEN")


def test_providers_without_credentials_are_skipped() -> None:
    client = ProxyUnionClient(providers=[FastStubProvider()])

    report = compare_providers(
        "https://example.com",
        client=client,
        environment={},
        providers=["fast"],
    )

    assert len(report.results) == 1
    result = report.results[0]
    assert result.executed is False
    assert result.missing_credentials == ("api_key (FAST_TOKEN)",)


def test_env_credentials_enable_execution() -> None:
    client = ProxyUnionClient(providers=[FastStubProvider()])

    def executor(spec: RequestSpec) -> ExecutionResult:
        assert spec.headers["X-Provider"] == "fast"
        return ExecutionResult(ok=True, elapsed=0.25, status_code=200)

    report = compare_providers(
        "https://example.com",
        client=client,
        environment={"FAST_TOKEN": "token"},
        executor=executor,
        providers=["fast"],
    )

    result = report.results[0]
    assert result.executed is True
    assert result.ok is True
    assert result.status_code == 200
    assert result.credential_sources["api_key"] == "env:FAST_TOKEN"
    assert result.score and result.score > 0


def test_ranking_prioritises_fast_successful_providers() -> None:
    client = ProxyUnionClient(providers=[FastStubProvider(), SlowStubProvider()])

    def executor(spec: RequestSpec) -> ExecutionResult:
        if spec.headers["X-Provider"] == "fast":
            return ExecutionResult(ok=True, elapsed=0.1, status_code=200)
        return ExecutionResult(ok=True, elapsed=1.0, status_code=200)

    report = compare_providers(
        "https://example.com",
        client=client,
        environment={"FAST_TOKEN": "fast", "SLOW_TOKEN": "slow"},
        executor=executor,
        providers=["fast", "slow"],
    )

    ranked = report.ranked()
    assert [result.provider for result in ranked[:2]] == ["fast", "slow"]
    assert ranked[0].score > ranked[1].score
