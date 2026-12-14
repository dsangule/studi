"""Smoke tests for the studi package."""

from typer.testing import CliRunner

import studi
from studi.cli import app


def test_import_studi() -> None:
    assert studi is not None


def test_cli_hello() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["hello"])
    assert result.exit_code == 0
    assert "Hello from studi!" in result.output
