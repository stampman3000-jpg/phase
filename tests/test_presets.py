#!/usr/bin/env python3
"""Exercise the converter and load the actual XPL chunks through the VST dispatcher."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "plugins/phase"
sys.path.insert(0, str(Path(os.environ["MPC_SDK"]) / "tools"))
import presets as sdk


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def chunk(path, manifest):
    data = sdk.read_xpl(path)
    uid, version, programs, chunk = sdk.fxb_unwrap(data["state"])
    assert (uid, version, programs) == (sdk.plugin_uid(manifest), 1100, 1), path.name
    assert data["plugin"]["file"] == "VST:Phase", path.name
    assert data["plugin"]["manufacturer"] == "Stampman3000", path.name
    return chunk


def check_converter(work, manifest):
    plugin_folder = work / sdk.folder_name(manifest)
    input_root = plugin_folder / "Content/banks"
    input_root.mkdir(parents=True)
    shutil.copy2(ROOT / "tests/fixtures/test_bank.json", input_root / "00_fixture.json")
    write_json(input_root / "10_picked.json", {
        "title": "Pick/Pack",
        "base": {"volume": 70, "l2_mix": 15, "l2_fine": -20, "l1_wave1": 7},
        "candidates": [
            {"name": "Skipped", "params": {"volume": 10}},
            {"name": "Bright-Lead", "category": "playful", "pick": True,
             "params": {"volume": 73.25, "l2_mix": False, "l2_fine": -3.5,
                        "l1_wave1": 2.6, "dcw_att": "bad", "meter_r": 7}},
            {"name": "False", "pick": False, "params": {"volume": 15}},
        ],
    })
    write_json(input_root / "20_choices.json", {
        "pack": "Selected",
        "presets": [
            {"name": "Skipped Too", "pick": False, "params": {"l2_fine": 15}},
            {"name": "Kept Bell?", "category": "Keys", "params": {"dcw_env": 60}},
        ],
        "candidates": [{"name": "Ignored", "pick": True, "params": {"dcw_env": 1}}],
    })
    write_json(input_root / "Folder-Pack/Keys/Subfolder/Solo_Bell.json", {
        "params": {"space_send": 33, "space_decay": 50},
    })
    # Legacy single presets ignore a top-level base.
    write_json(input_root / "Solo_Saw.JSON", {
        "base": {"volume": 1},
        "params": {"space_decay": 62, "mod_mode": True},
    })
    (input_root / "bad.json").write_text("{ bad json", encoding="utf-8")
    output = work / "Export"
    converter = [sys.executable, ROOT / "tools/convert_banks.py"]
    subprocess.run([*converter, input_root, "--out", output], check=True)
    expected = [
        ("100-00 fixture-Keys-Fixture Sine.xpl", {"volume": 80, "l1_wave1": 3, "space_send": 25}),
        ("101-00 fixture-Misc-Fixture Pluck.xpl", {"dcw_timbre": 100, "l2_fine": -60, "meter_l": 0}),
        ("102-10 picked-Misc-Bright Lead.xpl", {"volume": 73.25, "l1_wave1": 3, "l2_mix": 0, "l2_fine": -4,
                                               "dcw_att": 44, "meter_r": 0}),
        ("103-20 choices-Keys-Kept Bell.xpl", {"volume": 84, "dcw_env": 60}),
        ("104-Folder Pack-Keys-Solo Bell.xpl", {"volume": 84, "space_send": 33}),
        ("105-Solo Saw-Solo Saw.xpl", {"volume": 84, "space_decay": 62, "mod_mode": 1}),
    ]
    files = sorted(output.glob("*.xpl"))
    assert [path.name for path in files] == [name for name, _ in expected]
    for path, (_, wanted) in zip(files, expected, strict=True):
        values, extra = sdk.parse_chunk(chunk(path, manifest))
        assert len(values) == 36 and not extra
        for param, value in wanted.items():
            assert abs(values[param] - value) < 1e-5, (path.name, param, value, values[param])

    single = work / "Single"
    subprocess.run([*converter, input_root / "Solo_Saw.JSON", "--out", single, "--start", "200"], check=True)
    export, = single.glob("*.xpl")
    assert export.name == "200-Solo Saw-Solo Saw.xpl"
    assert chunk(export, manifest) == chunk(files[-1], manifest)
    for source, expected_name, root_export in (
        (input_root / "Folder-Pack", "100-Folder Pack-Keys-Solo Bell.xpl", files[4]),
        (input_root / "10_picked.json", "100-10 picked-Misc-Bright Lead.xpl", files[2]),
    ):
        pack_export = work / f"Export {source.stem}"
        subprocess.run([*converter, source, "--out", pack_export], check=True)
        preset, = pack_export.glob("*.xpl")
        assert preset.name == expected_name
        assert chunk(preset, manifest) == chunk(root_export, manifest)
    preserved = export.read_bytes()
    repeat = subprocess.run([*converter, input_root, "--out", single], capture_output=True, text=True)
    assert repeat.returncode and "choose a new export directory" in repeat.stderr
    assert export.read_bytes() == preserved

    duplicates = work / "duplicate.json"
    write_json(duplicates, {"presets": [
        {"name": "Same-Sound", "params": {}}, {"name": "same sound", "params": {}},
    ]})
    duplicate_output = work / "Duplicate"
    result = subprocess.run([*converter, duplicates, "--out", duplicate_output], capture_output=True, text=True)
    assert result.returncode and "same as preset" in result.stderr and not duplicate_output.exists()
    print("PASS  banks root, single folder, single pack file, single preset, and duplicate and overwrite checks", flush=True)
    return plugin_folder, files


def main():
    manifest = sdk.load_manifest(PROJECT)
    registry = sdk.describe(str(PROJECT), manifest)
    bundle = PROJECT / "build" / sdk.folder_name(manifest)
    factory = sorted((bundle / "Presets").glob("*.xpl"))
    source = sdk.resolve(sdk.load_source(PROJECT), registry, sdk.Report())
    assert len(factory) == len(source) == 32
    assert [path.stem for path in factory] == [entry["stem"] for entry in source]
    native = registry["_library"]
    legacy = os.environ.get("PHASE_LEGACY")

    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        legacy_folder, expansion = check_converter(work, manifest)
        chunks = work / "Chunks"
        chunks.mkdir()
        for index, path in enumerate(factory + expansion):
            (chunks / f"{index}.chunk").write_bytes(chunk(path, manifest))
        cmd = [sys.argv[1], native, chunks]
        if legacy:
            cmd.append(Path(legacy).resolve())
        subprocess.run(cmd, env={**os.environ, "MPC_PLUGIN_FOLDER": str(legacy_folder)}, check=True)


if __name__ == "__main__":
    main()
