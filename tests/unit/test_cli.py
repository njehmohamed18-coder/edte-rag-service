from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from src import cli


@pytest.mark.parametrize("command", ["query", "ingest"])
@pytest.mark.parametrize("failure", ["error response", "unreachable"])
def test_failures_are_reported_with_exit_code_1(
    command: str, failure: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def post(*args: object, **kwargs: object) -> httpx.Response:
        if failure == "unreachable":
            raise httpx.ConnectError("refused")
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(httpx, "post", post)
    document = tmp_path / "policy.md"
    document.write_text("Policy")
    argument = str(document) if command == "ingest" else "Why?"
    result = CliRunner().invoke(cli.app, [command, argument])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert ("Could not reach" if failure == "unreachable" else "boom") in result.output
