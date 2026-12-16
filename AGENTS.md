# AGENTS.md — Build & Maintenance Guide for Phase

## Project Identity
- **Plugin Name:** Phase (`UID: PHSE`, vendor `Stampman3000`, kind `instrument`)
- **Repository:** `stampman3000-jpg/phase`
- **License:** `GPL-3.0-or-later` (derived from [CrispyZebra](https://github.com/hugelton/CrispyZebra) by Leo Kuroshita `@kurogedelic`, pinned upstream commit `db6af5c`)
- **Targets** are Akai MPC standalone ARMv7 and AArch64, plus MPC desktop on Apple silicon and Intel Macs.

## Repository Layout
- `dsp/CrispyZebra.h` — Modified CrispyZebra phase-distortion core (interpolated unipolar cosine LUT, convex DCW curve, exponential resonant windows, pitched LFSR phase-noise, zero-click voice stealing, oldest-held overlapping Note-Off, per-voice aged drift, 11.8 kHz silk LPF).
- `dsp/PhaseEngine.h` — Host-independent stereo wrapper adding dual-tap sine-LFO stereo BBD chorus, tempo-synced diffused stereo Space FX (true pre-delay send), and C1/C2-smooth output peak protector.
- `bridge/PhasePresets.h` defines the original factory sounds for DSP tests. The shipped Factory bank is `plugins/phase/presets/presets.json`, keyed by stable parameter ID in released order.
- `plugins/phase/plugin.json` and `plugins/phase/src/PhasePlugin.cpp` define the SDK 1.2 instrument and its 32 automatable parameters plus four telemetry handles. Keep UID `PHSE`, parameter IDs, indices, ranges and declared defaults stable. Phase starts with Glassy Sine and ships the Factory XPLs without VST program registration.
- `tools/convert_banks.py` uses the old reader in `tools/PhaseBankLoader.h` to convert explicit legacy JSON inputs offline. Keep private sources and exports out of Git and release archives.
- `tools/gen_ui_assets.py`, `tools/gen_skins.py` and `tools/desktop.py` generate the touch art, plain `TUI.json` and `Q-Links.json`, and the desktop popout and Program Edit layouts. Preserve the column-grouped Q-Links and duplicate overlay keys.
- `tests/` covers the DSP, Q-Links, legacy bank reader, offline converter, Factory state and legacy chunk compatibility.

## Build & Test Commands

Use Python 3.10 or later with Pillow, Clang for tests and conversion, and Plugin Builder SDK v1.2 at `0e1866d2bb7d7527b4a1bde532aa754516bd0544`. CI pins the same SDK revision.

```bash
export MPC_SDK=/path/to/mpc-plugin-builder-sdk-1.2
bash tools/build_all.sh
bash tools/run_tests.sh
```

The build generates art, builds native first, then builds both ARM binaries and unsigned `macOS-arm64` and `macOS-intel64` bundles into one SDK plugin folder. It verifies all four relative library paths, runs strict SDK and preset checks, and generates skin previews. Set `PHASE_LEGACY` to an original 1.0.3 native library to add byte-level legacy comparisons.

## Compiler Flags (via Akai MPC SDK `tools/build.py`)
- **Common flags:** `-std=c++17 -O2 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -ffunction-sections -fdata-sections -Wall -Wextra`
- **ARMv7 (`file32: VST/phase-arm32.so`):** Zig `-target arm-linux-gnueabihf.2.31 -mcpu=cortex_a17` (GCC equivalent: `-march=armv7-a -mfpu=neon-vfpv4 -mfloat-abi=hard`)
- **AArch64 (`file64: VST/phase-arm64.so`):** Zig `-target aarch64-linux-gnu.2.31 -mcpu=cortex_a55` (GCC equivalent: `-march=armv8-a`)

## Release & Repo Rules
- For catalogue builds, set `OPEN_MPC` when running `tools/build_all.sh`. The script creates separate Open MPC installer zips with both Mac bundles and validates them with `catalog_check.py --catalog`.
- The two pack types must contain the 32 Factory XPLs, `version.xml`, the 270 × 110 Sounds tile and the 64 × 64 Track Edit icon. Commit changes to their generator. Keep tile-only work out of releases and catalogue PRs.
- Build folder-only deploy zips from the SDK output, with the plugin folder at the root. Use `file32` only for Gen1 and `file64` only for Gen2. Keep `plugin.json` on numeric `X.Y.Z` with UID `PHSE`. Keep `.sh` files and `.DS_Store` out of these zips.
- Commit as `Stampman3000 <stampman3000@gmail.com>`.
- Never commit `build/`, `dist/`, `build_tests/`, `.so`, `.dylib`, `.zip`, or generated PNGs.
- Never embed third-party manufacturer names or logos in the plugin name, skin artwork, or screenshot.
- Never delete, replace, or re-upload published release zips — cut a new version tag for fixes.
- Validate catalogue zips with `python3 "$OPEN_MPC/tools/catalog_check.py" <zip> --catalog` against latest `open-mpc/mpc-vst-plugins` `main`.
- Keep source and build flags public, tag the commit used for the two catalogue builds, and use `pluginList-arm-64bit` for Gen2 legacy registration.
- Ask Johnny before MPC access, MPC desktop installation, pushes, remote changes, tags, releases, PRs or any public action.
