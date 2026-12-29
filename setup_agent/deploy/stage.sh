#!/usr/bin/env bash
# Create a self-contained, public-only Docker context. Never upload the repository.
set -euo pipefail
cd "$(dirname "$0")/../.."
stage=$(mktemp -d "${TMPDIR:-/tmp}/dubai-setup.XXXXXXXX")
python -m build --wheel --no-isolation --outdir "$stage" >&2
cp setup_agent/deploy/{fly.toml,Dockerfile} "$stage/"
python - "$stage" <<'PY'
import sys,io,zipfile
from setup_agent.companion import build_zip
from pathlib import Path
with zipfile.ZipFile(io.BytesIO(build_zip())) as archive:
    for entry in archive.namelist():
        if '/setup_agent/' in entry:
            path = Path(sys.argv[1]) / entry.split('/',1)[1]
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(archive.read(entry))
PY
echo "$stage"
