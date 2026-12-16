"""Build and verify direct MPC zips and optional Open MPC catalogue zips."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

from catalog_desktop import MAC_KEYS, desktop_files, include_desktop

TARGETS = (("Gen1", "armv7", "file32"), ("Gen2", "aarch64", "file64"))
LIBRARY_KEYS = {"file", "file32", "file64", "macOS-arm64", "macOS-intel64", "windows-arm64", "windows-intel64"}
IMAGES = {f"Plugin Skins/browser_images/{name}.png" for name in ("soundsmode", "trackedit")}


def check_payload(path, prefix, key, plugin, expected, direct):
    if not direct:
        expected = expected | {"mpc-plugin.json", "plugin-meta.xml"}
    with zipfile.ZipFile(path) as archive:
        files = [entry for entry in archive.infolist() if not entry.is_dir()]
        inside = [entry for entry in files if entry.filename.startswith(prefix)]
        payload = {entry.filename.removeprefix(prefix) for entry in inside}
        if payload != expected or len(inside) != len(expected) or (direct and len(files) != len(inside)):
            raise ValueError(f"{path.name}: unexpected files in the archive")
        if any(stat.S_ISLNK(entry.external_attr >> 16) for entry in inside):
            raise ValueError(f"{path.name}: symlink in the MPC payload")
        manifest = json.loads(archive.read(prefix + "plugin.json"))
        if any(manifest[field] != plugin[field] for field in ("name", "manufacturer", "version")):
            raise ValueError(f"{path.name}: plugin identity differs from the build")
        uids = {plugin["uid"]} if direct else {plugin["uid"], "0x" + plugin["uid"].encode("ascii").hex()}
        if manifest["uid"] not in uids:
            raise ValueError(f"{path.name}: plugin UID differs from the build")
        keys = (key,) if direct else (key, *MAC_KEYS)
        if {field: manifest[field] for field in LIBRARY_KEYS & manifest.keys()} != {field: plugin[field] for field in keys}:
            raise ValueError(f"{path.name}: unexpected libraries in plugin.json")
        if archive.testzip() is not None:
            raise ValueError(f"{path.name}: corrupt ZIP member")


def package_and_check(project, repo, license_id, version, open_mpc):
    source = json.loads((project / "plugin.json").read_text(encoding="utf-8"))
    name = source["name"]
    version = version or source["version"]
    slug = name.lower()
    if version != source["version"] or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("the release version must match the numeric version in plugin.json")

    folder = project / "build" / f"{source['manufacturer']} - VST - {name}"
    plugin = json.loads((folder / "plugin.json").read_text(encoding="utf-8"))
    if any(plugin[key] != source[key] for key in ("name", "manufacturer", "uid", "version", "file32", "file64")):
        raise ValueError("built plugin.json differs from source")

    entries = json.loads((project / "presets/presets.json").read_text(encoding="utf-8"))["presets"]
    factory = {f"Presets/{number:03d}-Factory-{entry['name']}.xpl" for number, entry in enumerate(entries, 1)}
    actual = {file.relative_to(folder).as_posix() for file in (folder / "Presets").rglob("*") if file.is_file()}
    if len(entries) != 32 or actual != factory:
        raise ValueError("expected the exact set of 32 free Factory XPLs")

    skins = folder / "Plugin Skins"
    art = set()
    for path in skins.rglob("*"):
        if path.is_symlink() or path.name == ".DS_Store" or path.suffix.lower() in {".sh", ".xpl"}:
            raise ValueError(f"unexpected file in shared skins: {path.name}")
        if path.is_file():
            art.add(path.relative_to(folder).as_posix())
    if not IMAGES <= art:
        raise ValueError("the Sounds and Track Edit PNGs are required")
    shared = art | factory | {"version.xml"}
    for rel in shared | {plugin["file32"], plugin["file64"]}:
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts or not (folder / path).is_file():
            raise ValueError(f"invalid SDK output path: {rel}")
        if any((folder / member).is_symlink() for member in (path, *path.parents)):
            raise ValueError(f"symlink in SDK output: {rel}")

    desktop = set(desktop_files(folder, plugin)) if open_mpc else set()
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as directory:
        work = Path(directory)
        stage = work / folder.name
        archives = work / "archives"
        archives.mkdir()
        standalone = {key: value for key, value in plugin.items() if key not in LIBRARY_KEYS}
        for rel in sorted(shared | {plugin["file32"], plugin["file64"]}):
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / rel, target)
        (stage / "plugin.json").write_text(json.dumps(
            {**standalone, "file32": plugin["file32"], "file64": plugin["file64"]}, indent=2) + "\n", encoding="utf-8")

        if open_mpc:
            subprocess.run([sys.executable, open_mpc / "sdk_release.py", stage,
                            "--version", version, "--id", slug, "--repo", repo, "--license", license_id,
                            "-o", archives], check=True)

        for gen, arch, key in TARGETS:
            binary = plugin[key]
            expected = shared | {binary, "plugin.json"}
            path = archives / f"{name}-{version}-{gen}.zip"
            prefix = f"{folder.name}/"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                for rel in sorted(shared | {binary}):
                    archive.write(stage / rel, prefix + rel)
                archive.writestr(prefix + "plugin.json", json.dumps({**standalone, key: binary}, indent=2) + "\n")
            check_payload(path, prefix, key, plugin, expected, direct=True)
            if open_mpc:
                catalog = archives / f"{name}-{version}-mpc-{arch}.zip"
                include_desktop(catalog, folder, plugin)
                subprocess.run([sys.executable, open_mpc / "catalog_check.py", catalog, "--catalog",
                                "--expect-id", slug, "--expect-repo", repo, "--require-portable"], check=True)
                check_payload(catalog, f"{name}-{version}/portable/{prefix}", key, plugin, expected | desktop, direct=False)

        for archive in sorted(archives.glob("*.zip")):
            archive.replace(dist / archive.name)
            print(f"OK: {dist / archive.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--license", required=True)
    parser.add_argument("--version")
    parser.add_argument("projects", nargs="+", type=Path)
    args = parser.parse_args()
    open_mpc = Path(os.environ["OPEN_MPC"]) / "tools" if os.environ.get("OPEN_MPC") else None
    try:
        for project in args.projects:
            package_and_check(project, args.repo, args.license, args.version, open_mpc)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Phase packaging failed: {error}\n")
