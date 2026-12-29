"""Companion ZIP allowlist and first-run behaviour. No app is started or package installed."""

import os
import runpy
import subprocess
import venv
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest
from setup_agent import companion


@pytest.fixture
def package(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "setup_agent"
    static = base / "static"
    static.mkdir(parents=True)
    for name in (*companion._MODULES, "unrelated.py", ".env"):
        (base / name).write_text("# test")
    for name in (
        "index.html",
        "app.js",
        "style.css",
        "AGPL-LICENSE.txt",
        "MCP-LICENSE.txt",
        "font-LICENSE.txt",
        "sans.woff2",
        "skyline.webp",
        "icons.svg",
        "logo.svg",
        "private.json",
        ".hidden.woff2",
    ):
        (static / name).write_text(name)
    (base / "tests").mkdir()
    (base / "tests/test_workflow.py").touch()
    monkeypatch.setattr(companion, "_PACKAGE", base)
    return base


def test_archive_is_self_contained_and_repeatable(package: Path) -> None:
    data = companion.build_zip()
    assert companion.build_zip() == data
    with ZipFile(BytesIO(data)) as archive:
        assert archive.testzip() is None
        prefix = "Dubai-Setup-Agent/"
        names = {item.removeprefix(prefix) for item in archive.namelist()}
        assert names == {
            "run.py",
            "run.bat",
            "run.command",
            "README.txt",
            *(f"setup_agent/{module}" for module in companion._MODULES),
            "setup_agent/static/index.html",
            "setup_agent/static/style.css",
            "setup_agent/static/app.js",
            "setup_agent/static/logo.svg",
            "setup_agent/static/icons.svg",
            "setup_agent/static/skyline.webp",
            "setup_agent/static/sans.woff2",
            "setup_agent/static/font-LICENSE.txt",
            "setup_agent/static/AGPL-LICENSE.txt",
            "setup_agent/static/MCP-LICENSE.txt",
        }
        assert b"AGPL-3.0-only" in archive.read(prefix + "README.txt")
        assert b"mcp-dubai 0.5.0 release uses the MIT licence" in archive.read(
            prefix + "README.txt"
        )
        assert archive.getinfo(prefix + "run.command").external_attr >> 16 & 0o111
        assert b"\r\n" in archive.read(prefix + "run.bat")
        assert (
            archive.read(prefix + "setup_agent/static/app.js")
            == (package / "static/app.js").read_bytes()
        )


def test_archive_rejects_linked_files(package: Path) -> None:
    try:
        (package / "static/external.woff2").symlink_to(package / ".env")
    except OSError:
        pytest.skip("This system does not allow symlinks.")
    with pytest.raises(ValueError, match="unsafe"):
        companion.build_zip()


def test_launcher_reuses_successful_install(package: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with ZipFile(BytesIO(companion.build_zip())) as archive:
        script = Path(archive.extract("Dubai-Setup-Agent/run.py", package.parent))
    env = script.parent / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.touch()
    create = Mock()
    install = Mock(side_effect=[subprocess.CalledProcessError(1, "pip"), None])
    start = Mock(return_value=0)
    monkeypatch.setattr(venv, "create", create)
    monkeypatch.setattr(subprocess, "run", install)
    monkeypatch.setattr(subprocess, "call", start)

    with pytest.raises(SystemExit, match="Setup failed"):
        runpy.run_path(str(script))
    start.assert_not_called()
    assert not (env / ".setup-ready").exists()
    for _ in range(2):
        with pytest.raises(SystemExit) as exc:
            runpy.run_path(str(script))
        assert exc.value.code == 0
    assert create.call_count == install.call_count == start.call_count == 2
    create.assert_called_with(env, with_pip=True)
    assert "mcp-dubai==0.5.0" in install.call_args.args[0]
    start.assert_called_with(
        [python, "-E", "-s", "-m", "setup_agent", "--local", "--open"], cwd=script.parent
    )
