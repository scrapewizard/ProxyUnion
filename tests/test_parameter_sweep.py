from __future__ import annotations

import io
import json
from contextlib import redirect_stdout

import pytest

import importlib

sweep_module = importlib.import_module("proxyunion.testing.parameter_sweep")
from proxyunion.executor import ExecutionResult
from proxyunion.testing import parameter_sweep as run_parameter_sweep
from proxyunion.testing.parameter_sweep import ParameterSweepReport, SweepResult


def test_parameter_sweep_collects_results():
    combinations = [
        {"api_key": "key-one", "render": True},
        {"api_key": "key-two", "render": False},
    ]
    responses = iter(
        [
            ExecutionResult(ok=True, elapsed=0.12, status_code=200),
            ExecutionResult(ok=False, elapsed=0.34, status_code=500, error="Internal error"),
        ]
    )

    report = run_parameter_sweep(
        "scraperapi",
        "https://example.com",
        combinations,
        executor=lambda spec: next(responses),
    )

    assert [result.combination for result in report.results] == combinations
    assert report.results[0].ok is True
    assert report.results[0].status_code == 200
    assert pytest.approx(report.results[0].elapsed, rel=1e-6) == 0.12
    assert report.results[0].error is None

    assert report.results[1].ok is False
    assert report.results[1].status_code == 500
    assert pytest.approx(report.results[1].elapsed, rel=1e-6) == 0.34
    assert report.results[1].error == "Internal error"


def test_parameter_sweep_reports_provider_errors():
    combinations = [{}]

    report = run_parameter_sweep("scraperapi", "https://example.com", combinations)

    assert len(report.results) == 1
    result = report.results[0]
    assert result.ok is False
    assert result.request is None
    assert "api_key" in result.error


def test_cli_formats_table(monkeypatch):
    expected_combinations = [
        {"api_key": "key-one", "render": True},
        {"api_key": "key-two", "country": "de"},
    ]
    report = ParameterSweepReport(
        provider="scraperapi",
        target_url="https://example.com",
        metadata={},
        results=(
            SweepResult(
                combination=expected_combinations[0],
                request=None,
                ok=True,
                status_code=200,
                elapsed=0.42,
            ),
            SweepResult(
                combination=expected_combinations[1],
                request=None,
                ok=False,
                error="boom",
            ),
        ),
    )

    def fake_parameter_sweep(provider, url, combinations, **kwargs):
        assert provider == "scraperapi"
        assert url == "https://example.com"
        assert combinations == expected_combinations
        assert kwargs["timeout"] == 5
        return report

    monkeypatch.setattr(sweep_module, "parameter_sweep", fake_parameter_sweep)

    buffer = io.StringIO()
    argv = [
        "scraperapi",
        "https://example.com",
        "-c",
        json.dumps(expected_combinations[0]),
        "-c",
        json.dumps(expected_combinations[1]),
        "--timeout",
        "5",
    ]
    with redirect_stdout(buffer):
        exit_code = sweep_module.main(argv)

    output = buffer.getvalue()
    assert exit_code == 0
    assert "Provider: scraperapi" in output
    assert "Target URL: https://example.com" in output
    assert "#  Options" in output

    lines = output.splitlines()
    line_one = next(line for line in lines if line.strip().startswith("1  api_key"))
    line_two = next(line for line in lines if line.strip().startswith("2  api_key"))
    assert "api_key=\"key-one\", render=true" in line_one
    assert "yes" in line_one
    assert "api_key=\"key-two\", country=\"de\"" in line_two
    assert "no" in line_two
    assert "boom" in output
