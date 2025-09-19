"""Helpers for benchmarking option combinations against a provider."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

from ..client import ProxyUnionClient, ProviderError
from ..executor import ExecutionResult, SupportsRequest, execute_request
from ..models import RequestSpec
from ..providers import OptionMetadata


@dataclass(frozen=True)
class SweepResult:
    """Outcome of executing a single option combination."""

    combination: Mapping[str, Any]
    request: Optional[RequestSpec]
    ok: bool
    status_code: Optional[int] = None
    elapsed: Optional[float] = None
    error: Optional[str] = None
    reason: Optional[str] = None


@dataclass(frozen=True)
class ParameterSweepReport:
    """Structured results returned by :func:`parameter_sweep`."""

    provider: str
    target_url: str
    metadata: Mapping[str, OptionMetadata]
    results: Sequence[SweepResult]

    def successful(self) -> Sequence[SweepResult]:
        """Return only the successful executions."""

        return tuple(result for result in self.results if result.ok)

    def failed(self) -> Sequence[SweepResult]:
        """Return only the failed executions."""

        return tuple(result for result in self.results if not result.ok)


def parameter_sweep(
    provider: str,
    target_url: str,
    combinations: Iterable[Mapping[str, Any]],
    *,
    client: Optional[ProxyUnionClient] = None,
    timeout: Optional[float] = None,
    session: Optional[SupportsRequest] = None,
    executor: Optional[Callable[[RequestSpec], ExecutionResult]] = None,
) -> ParameterSweepReport:
    """Execute *combinations* against *provider* and collect the outcomes."""

    proxy_client = client or ProxyUnionClient()
    metadata = proxy_client.describe_provider(provider)

    def _execute(spec: RequestSpec) -> ExecutionResult:
        if executor is not None:
            return executor(spec)
        return execute_request(spec, timeout=timeout, session=session)

    results: list[SweepResult] = []
    for combination in combinations:
        options = dict(combination)
        try:
            spec = proxy_client.build_request(provider, url=target_url, options=options)
        except ProviderError as exc:
            results.append(
                SweepResult(
                    combination=dict(options),
                    request=None,
                    ok=False,
                    error=str(exc),
                )
            )
            continue

        execution = _execute(spec)
        results.append(
            SweepResult(
                combination=dict(options),
                request=spec,
                ok=execution.ok,
                status_code=execution.status_code,
                elapsed=execution.elapsed,
                error=execution.error,
                reason=execution.reason,
            )
        )

    return ParameterSweepReport(provider=provider, target_url=target_url, metadata=metadata, results=tuple(results))


def _format_options(options: Mapping[str, Any]) -> str:
    if not options:
        return "(no additional options)"
    parts = [f"{key}={json.dumps(value)}" for key, value in sorted(options.items())]
    return ", ".join(parts)


def _format_table(report: ParameterSweepReport) -> Sequence[str]:
    header = ["#", "Options", "OK", "Status", "Elapsed (s)", "Error"]
    rows = [header]
    for index, result in enumerate(report.results, start=1):
        rows.append(
            [
                str(index),
                _format_options(result.combination),
                "yes" if result.ok else "no",
                "-" if result.status_code is None else str(result.status_code),
                "-" if result.elapsed is None else f"{result.elapsed:.3f}",
                result.error or "-",
            ]
        )

    widths = [max(len(row[col]) for row in rows) for col in range(len(header))]
    lines: list[str] = []
    for row in rows:
        padded = [cell.ljust(widths[idx]) for idx, cell in enumerate(row)]
        lines.append("  ".join(padded))
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for ``proxyunion-parameter-sweep`` console script."""

    parser = argparse.ArgumentParser(description="Execute multiple option combinations against a provider")
    parser.add_argument("provider", help="Registered provider name")
    parser.add_argument("url", help="Target URL to scrape")
    parser.add_argument(
        "-c",
        "--combo",
        dest="combinations",
        action="append",
        required=True,
        metavar="JSON",
        help="JSON encoded mapping of normalised options",
    )
    parser.add_argument("--timeout", type=float, default=None, help="Request timeout passed to execute_request")
    args = parser.parse_args(argv)

    combinations = [json.loads(combo) for combo in args.combinations]
    report = parameter_sweep(args.provider, args.url, combinations, timeout=args.timeout)

    print(f"Provider: {report.provider}")
    print(f"Target URL: {report.target_url}")
    print()
    for line in _format_table(report):
        print(line)
    return 0


__all__ = [
    "ParameterSweepReport",
    "SweepResult",
    "parameter_sweep",
    "main",
]
