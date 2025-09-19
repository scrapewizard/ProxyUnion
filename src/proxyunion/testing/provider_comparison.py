"""Helpers for probing every registered provider with real credentials."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

from ..client import ProxyUnionClient, ProviderError
from ..executor import ExecutionResult, SupportsRequest, execute_request
from ..models import RequestSpec
from ..providers import OptionMetadata


@dataclass(frozen=True)
class ProviderResult:
    """Outcome of probing a single provider."""

    provider: str
    executed: bool
    ok: Optional[bool]
    status_code: Optional[int]
    elapsed: Optional[float]
    error: Optional[str]
    missing_credentials: Sequence[str]
    credential_sources: Mapping[str, str]
    request: Optional[RequestSpec]
    score: Optional[float]

    def recommendation(self) -> str:
        """Return a human readable recommendation string."""

        if not self.executed:
            if self.missing_credentials:
                return "Skipped (credentials missing)"
            if self.error:
                return "Skipped (build error)"
            return "Skipped"
        if not self.ok:
            return "Failed"
        if self.score is None:
            return "Successful"
        if self.score >= 0.5:
            return "Recommended"
        return "Retest"


@dataclass(frozen=True)
class ProviderComparisonReport:
    """Structured results returned by :func:`compare_providers`."""

    target_url: str
    metadata: Mapping[str, Mapping[str, OptionMetadata]]
    results: Sequence[ProviderResult]

    def ranked(self) -> Sequence[ProviderResult]:
        """Return providers ordered from best to worst."""

        def _rank_key(result: ProviderResult) -> tuple[Any, ...]:
            executed = 1 if result.executed and result.ok else 0
            score = result.score if result.score is not None else 0.0
            latency = result.elapsed if result.elapsed is not None else float("inf")
            return (-executed, -score, latency, result.provider)

        return tuple(sorted(self.results, key=_rank_key))

    def recommended(self) -> Sequence[ProviderResult]:
        """Return only the providers that succeeded and scored well."""

        return tuple(result for result in self.ranked() if result.executed and result.ok)


def _score_result(execution: ExecutionResult) -> float:
    if not execution.ok:
        return 0.0
    elapsed = execution.elapsed or 0.0
    return 1.0 / (1.0 + max(elapsed, 0.0))


def _format_missing(meta: OptionMetadata) -> str:
    if meta.environment_key:
        return f"{meta.name} ({meta.environment_key})"
    return meta.name


def compare_providers(
    target_url: str,
    *,
    client: Optional[ProxyUnionClient] = None,
    default_options: Optional[Mapping[str, Any]] = None,
    provider_options: Optional[Mapping[str, Mapping[str, Any]]] = None,
    credentials: Optional[Mapping[str, Mapping[str, Any]]] = None,
    timeout: Optional[float] = None,
    session: Optional[SupportsRequest] = None,
    executor: Optional[Callable[[RequestSpec], ExecutionResult]] = None,
    environment: Optional[Mapping[str, str]] = None,
    providers: Optional[Iterable[str]] = None,
) -> ProviderComparisonReport:
    """Execute a smoke test across registered providers."""

    proxy_client = client or ProxyUnionClient()
    available = list(providers or proxy_client.available_providers())
    env = environment or os.environ
    default_opts = dict(default_options or {})
    per_provider_opts = {name: dict(options) for name, options in (provider_options or {}).items()}
    credential_overrides = {
        name: dict(values) for name, values in (credentials or {}).items()
    }

    def _execute(spec: RequestSpec) -> ExecutionResult:
        if executor is not None:
            return executor(spec)
        return execute_request(spec, timeout=timeout, session=session)

    metadata_index: dict[str, Mapping[str, OptionMetadata]] = {}
    results: list[ProviderResult] = []

    for provider in available:
        provider_metadata = proxy_client.describe_provider(provider)
        metadata_index[provider] = provider_metadata

        required_credentials = [meta for meta in provider_metadata.values() if meta.is_credential]
        provider_credentials: dict[str, Any] = {}
        credential_sources: dict[str, str] = {}
        missing: list[str] = []
        overrides = credential_overrides.get(provider, {})
        for meta in required_credentials:
            value = None
            source = None
            if meta.name in overrides:
                value = overrides[meta.name]
                source = "provided"
            elif meta.environment_key:
                env_value = env.get(meta.environment_key)
                if env_value not in (None, ""):
                    value = env_value
                    source = f"env:{meta.environment_key}"
            if value in (None, ""):
                if meta.required:
                    missing.append(_format_missing(meta))
                continue
            provider_credentials[meta.name] = value
            credential_sources[meta.name] = source or "provided"

        if missing:
            results.append(
                ProviderResult(
                    provider=provider,
                    executed=False,
                    ok=None,
                    status_code=None,
                    elapsed=None,
                    error=None,
                    missing_credentials=tuple(missing),
                    credential_sources=credential_sources,
                    request=None,
                    score=None,
                )
            )
            continue

        combined_options: dict[str, Any] = dict(default_opts)
        combined_options.update(per_provider_opts.get(provider, {}))
        combined_options.update(provider_credentials)

        try:
            spec = proxy_client.build_request(provider, url=target_url, options=combined_options)
        except ProviderError as exc:
            results.append(
                ProviderResult(
                    provider=provider,
                    executed=False,
                    ok=None,
                    status_code=None,
                    elapsed=None,
                    error=str(exc),
                    missing_credentials=tuple(),
                    credential_sources=credential_sources,
                    request=None,
                    score=None,
                )
            )
            continue

        execution = _execute(spec)
        score = _score_result(execution)
        results.append(
            ProviderResult(
                provider=provider,
                executed=True,
                ok=execution.ok,
                status_code=execution.status_code,
                elapsed=execution.elapsed,
                error=execution.error,
                missing_credentials=tuple(),
                credential_sources=credential_sources,
                request=spec,
                score=score,
            )
        )

    return ProviderComparisonReport(target_url=target_url, metadata=metadata_index, results=tuple(results))


def _format_summary(report: ProviderComparisonReport) -> Sequence[str]:
    header = ["Provider", "Status", "Latency (s)", "Score", "Notes"]
    rows = [header]
    for result in report.results:
        if not result.executed:
            status = "skipped"
            latency = "-"
            score = "-"
            if result.missing_credentials:
                note = "missing: " + ", ".join(result.missing_credentials)
            elif result.error:
                note = f"error: {result.error}"
            else:
                note = "skipped"
        else:
            status = "ok" if result.ok else "failed"
            latency = "-" if result.elapsed is None else f"{result.elapsed:.3f}"
            score = "-" if result.score is None else f"{result.score:.3f}"
            note = result.error or ""
        rows.append([result.provider, status, latency, score, note or "-"])

    widths = [max(len(row[col]) for row in rows) for col in range(len(header))]
    lines: list[str] = []
    for row in rows:
        padded = [cell.ljust(widths[idx]) for idx, cell in enumerate(row)]
        lines.append("  ".join(padded))
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for ``proxyunion-provider-comparison`` console script."""

    parser = argparse.ArgumentParser(description="Compare registered providers using live credentials")
    parser.add_argument("url", help="Target URL to probe")
    parser.add_argument("--provider", action="append", dest="providers", help="Limit comparison to specific providers")
    parser.add_argument(
        "-o",
        "--option",
        action="append",
        dest="options",
        metavar="PROVIDER=JSON",
        help="Provider specific options encoded as JSON",
    )
    parser.add_argument(
        "-d",
        "--default-option",
        action="append",
        dest="default_options",
        metavar="JSON",
        help="JSON encoded mapping merged into every provider request",
    )
    parser.add_argument("--timeout", type=float, default=None, help="Request timeout passed to execute_request")
    args = parser.parse_args(argv)

    default_options: Mapping[str, Any] | None = None
    if args.default_options:
        merged: dict[str, Any] = {}
        for payload in args.default_options:
            merged.update(json.loads(payload))
        default_options = merged

    provider_options: dict[str, Mapping[str, Any]] = {}
    if args.options:
        for payload in args.options:
            if "=" not in payload:
                raise SystemExit("Provider options must be in the form provider=JSON")
            name, _, data = payload.partition("=")
            provider_options.setdefault(name, {}).update(json.loads(data))

    report = compare_providers(
        args.url,
        default_options=default_options,
        provider_options=provider_options,
        timeout=args.timeout,
        providers=args.providers,
    )

    print(f"Target URL: {report.target_url}")
    print()
    for line in _format_summary(report):
        print(line)

    ranked = report.ranked()
    recommendations = [result for result in ranked if result.executed and result.ok]
    if recommendations:
        print()
        print("Top recommendations:")
        for result in recommendations[:3]:
            latency = "-" if result.elapsed is None else f"{result.elapsed:.3f}s"
            score = "-" if result.score is None else f"{result.score:.3f}"
            print(f"  {result.provider}: {latency}, score {score}")

    return 0


__all__ = [
    "ProviderComparisonReport",
    "ProviderResult",
    "compare_providers",
    "main",
]
