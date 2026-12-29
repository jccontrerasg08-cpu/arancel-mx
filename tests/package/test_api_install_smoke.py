from __future__ import annotations

from pathlib import Path

from scripts.certify_package_install import smoke_commands


def test_clean_install_smoke_imports_fastapi_entrypoint_without_startup(tmp_path: Path) -> None:
    commands = smoke_commands(tmp_path / "arancel_mx-0.3.7.whl", tmp_path / "venv")
    python_snippets = [
        command[2]
        for command in commands
        if len(command) >= 3 and command[1] == "-c"
    ]

    assert any(
        "from arancel_mx.api.app import app" in snippet
        and "app.title == 'Arancel MX API'" in snippet
        for snippet in python_snippets
    )
    # The base install runs the MCP server without FastAPI; the API server comes with the `api` extra, installed
    # before the app is imported.
    assert any("find_spec('fastapi') is None" in snippet for snippet in python_snippets)
    assert any("'tools/list'" in snippet and "'arancel_mx', 'mcp'" in snippet for snippet in python_snippets)
    installs = [index for index, command in enumerate(commands) if command[1:4] == ["-m", "pip", "install"]]
    app_import = next(index for index, command in enumerate(commands)
                      if len(command) >= 3 and "from arancel_mx.api.app import app" in command[2])
    assert len(installs) == 2 and commands[installs[1]][-1].endswith(".whl[api]") and installs[1] < app_import
