#!/bin/bash
# Build Phase's shared standalone/macOS folder and per-generation MPC zips.
set -euo pipefail

cd "$(dirname "$0")/.."
export MPC_SDK="${MPC_SDK:?Set MPC_SDK to the Akai MPC Plugin Builder SDK 1.2 checkout}"
export PYTHONDONTWRITEBYTECODE=1
VERSION="1.1.0"
project=plugins/phase
tools="$MPC_SDK/tools"
desktop=macOS-arm64,macOS-intel64

python3 tools/gen_ui_assets.py
python3 tools/gen_skins.py
python3 "$tools/build.py" "$project" --target native --no-presets
python3 tools/desktop.py
python3 "$tools/build.py" "$project" --desktop --desktop-platforms "$desktop" --mac-sign none --no-validate

# The builder may report success after skipping a failed desktop target.
python3 - "$project" "$desktop" <<'PY'
import json
from pathlib import Path
import sys

project = Path(sys.argv[1])
source = json.loads((project / "plugin.json").read_text())
bundle = project / "build" / f"{source['manufacturer']} - VST - {source['name']}"
manifest = json.loads((bundle / "plugin.json").read_text())
for key in ("file32", "file64", *sys.argv[2].split(",")):
    if not manifest.get(key):
        raise SystemExit(f"{bundle.name}: missing {key} in built plugin.json")
    path = Path(manifest[key])
    if (path.is_absolute() or ".." in path.parts or not (bundle / path).exists()
            or any((bundle / member).is_symlink() for member in (path, *path.parents))):
        raise SystemExit(f"{bundle.name}: {key} must refer to a real plugin-relative library")
if any(path.is_symlink() for path in bundle.rglob("*")):
    raise SystemExit(f"{bundle.name}: symlink in shared plugin folder")
PY

python3 "$tools/validate.py" "$project" --strict
python3 "$tools/presets.py" check "$project"
python3 "$tools/preview_ui.py" "$project"
python3 tools/ci_release_check.py --repo stampman3000-jpg/phase --license GPL-3.0-or-later \
    --version "$VERSION" "$project"
