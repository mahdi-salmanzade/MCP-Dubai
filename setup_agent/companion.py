"""Build the opt-in desktop companion from an explicit list of distributable files."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

_PACKAGE = Path(__file__).parent
_MODULES = (
    "__init__.py",
    "__main__.py",
    "server.py",
    "workflow.py",
    "intent.py",
    "local_models.py",
    "companion.py",
)
_REQUIRED = ("index.html", "app.js", "style.css", "AGPL-LICENSE.txt", "MCP-LICENSE.txt")
_ART = ("logo.svg", "skyline.webp", "icons.svg")

_README = """Dubai Setup Agent • Local companion

Extract the whole ZIP into a new folder. Install Python 3.11 or newer from
https://www.python.org/downloads/ if needed. Review the included source before
running it. You do not need administrator access.

macOS or Linux
  Open a terminal in this folder and run bash run.command
  On macOS you can also double-click run.command if your settings permit.

Windows
  Double-click run.bat or run py -3 -I run.py from this folder.

The first run needs internet access. It creates a .venv inside this folder
and installs mcp-dubai 0.5.0 and the web server dependencies from PyPI.
The packaged reference data may differ from the hosted or development copy.
Confirm licence prices, visa capacity and eligibility with each authority.

The browser opens at http://127.0.0.1:8765. Keep the terminal open. Press
Ctrl+C there to stop the app. Delete the extracted folder to remove it.
Keep this local service on your own device. Do not expose it to a network.

Bring your own agent
  Codex uses the Codex CLI already signed in on your device. Run codex login
  in a terminal if needed. Codex sends the supplied input to OpenAI and may
  use your account allowance. Never paste passwords or tokens into the app.
  For a local model, start Ollama or LM Studio with a chat model loaded.
  Use only a trusted server. Some model servers forward prompts to the cloud.
  The built-in agent works without a separate model account.

Dubai Setup Agent is licensed under GNU AGPL version 3 only (AGPL-3.0-only).
See setup_agent/static/AGPL-LICENSE.txt. The source is included in this ZIP
and available at https://github.com/mahdi-salmanzade/MCP-Dubai

The separately installed mcp-dubai 0.5.0 release uses the MIT licence.
See setup_agent/static/MCP-LICENSE.txt and the included font and icon notices.
"""

_MAC = """#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec python3 -I run.py
"""
_WINDOWS = r"""@echo off
cd /d "%~dp0" || exit /b 1
where py.exe >nul 2>nul
if errorlevel 1 (
    python -I run.py
) else (
    py -3 -I run.py
)
if errorlevel 1 pause
"""
_LAUNCHER = '''"""Start the local-only Dubai Setup Agent using a private Python environment."""

import os
import subprocess
import sys
import venv
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Dubai Setup Agent needs Python 3.11 or newer.")

root = Path(__file__).resolve().parent
env = root / ".venv"
python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
packages = ("mcp-dubai==0.5.0", "uvicorn>=0.35,<1", "starlette>=0.48,<2", "tzdata")
marker = env / ".setup-ready"
version = " ".join(packages)
try:
    if not (python.is_file() and marker.is_file() and marker.read_text() == version):
        print("Installing Dubai Setup Agent dependencies in .venv from PyPI...", flush=True)
        venv.create(env, with_pip=True)
        subprocess.run(
            [python, "-I", "-m", "pip", "--isolated", "install", "--no-input",
             "--index-url", "https://pypi.org/simple", *packages],
            check=True, cwd=root,
        )
        marker.write_text(version)
    print("Opening http://127.0.0.1:8765. Press Ctrl+C to stop.", flush=True)
    sys.exit(subprocess.call(
        [python, "-E", "-s", "-m", "setup_agent", "--local", "--open"], cwd=root
    ))
except KeyboardInterrupt:
    pass
except (OSError, subprocess.CalledProcessError):
    sys.exit("Setup failed. Check Python, venv support and internet access, then try again.")
'''


def build_zip() -> bytes:
    """Include only the app, static assets, licences and launchers, never a workspace tree."""
    static = _PACKAGE / "static"
    if static.is_symlink():
        raise ValueError("The app static directory must be local.")
    assets = set(_REQUIRED)
    for path in static.iterdir():
        if (
            not path.name.startswith(".")
            and path.is_file()
            and (path.name in _ART or path.match("*.woff2") or path.match("*LICENSE*.txt"))
        ):
            assets.add(path.name)
    paths = [_PACKAGE / name for name in _MODULES] + [static / name for name in sorted(assets)]
    files = {
        "README.txt": _README.encode(),
        "run.command": _MAC.encode(),
        "run.bat": _WINDOWS.replace("\n", "\r\n").encode(),
        "run.py": _LAUNCHER.encode(),
    }
    for path in paths:
        if path.is_symlink() or not path.is_file() or "\\" in path.name or ":" in path.name:
            raise ValueError(f"Missing or unsafe companion file: {path.name}")
        files[f"setup_agent/{path.relative_to(_PACKAGE).as_posix()}"] = path.read_bytes()

    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in files.items():
            entry = ZipInfo(f"Dubai-Setup-Agent/{name}")
            entry.create_system = 3  # Unix file permissions, also for ZIPs built on Windows.
            entry.external_attr = (0o100755 if name == "run.command" else 0o100644) << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    return output.getvalue()
