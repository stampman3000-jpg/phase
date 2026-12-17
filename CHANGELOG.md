# Changelog

All notable changes to Phase are documented here.

## 1.1.0 (unreleased)

- Migrated to MPC Plugin Builder SDK 1.2. One complete plugin folder contains the two standalone ARM libraries and the unsigned Apple silicon and Intel Mac bundles.
- Added a two-tab macOS popout, an instrument Program Edit panel and the round Track Edit icon. The touchscreen has larger labels, live values and wider faders.
- Package both Mac bundles in the catalogue ZIPs, keep legacy source pack names during conversion, and show the active voice count and voice limit in the status strip. Restore the percent sign on L2 Env Offset.
- Moved all 32 factory sounds to portable XPLs in their released order, with Glassy Sine first. Added an offline converter for legacy JSON banks and removed runtime scans and VST program registration. The SDK's Default slot does not overwrite restored chunks when an older host sends a program change.
- `tools/bank_to_xpl` writes one JSON bank as `NNN-Pack-Preset.xpl` files in `Presets/`, numbered after Factory. `MPC Documents/Phase Banks` is not read. A catalogue upgrade replaces Factory `.xpl` files and keeps other presets in that folder.
- Verified factory, converted bank and edited project chunks against 1.0.3 locally. MPC Sounds browser behaviour still needs testing in MPC.

## 1.0.3

- **Expansion preset bank loader (`bridge/PhaseBankLoader.h`):** Self-contained POSIX `dirent`/`stat` JSON loader (zero external deps, GLIBC 2.27 safe, never called on the audio thread) scanning `<drive>/MPC Documents/Phase Banks/` (persists across plugin updates), `<plugin folder>/Content/banks/`, and `<plugin folder>/banks/` on plugin load, appending expansion presets after the 32 factory presets grouped by category (`Cat: Name`, <= 23 chars). Skips malformed or unreadable files safely.
- **Post-chunk `effSetProgram` guard:** Ignores immediate `effSetProgram` calls for 500 ms after `effSetChunk` so MPC's Sounds browser does not stomp loaded user or expansion presets.
- **Bit-exact ARM32 CPU optimizations:** Replaced 64-bit software portamento divides with 32-bit hardware `sdiv` (skipping when already at target), hoisted per-block/per-voice invariants (`sr_inv`, `vib_norm`, `thermal_depth`, `lfo_ratio`) and active-voice compaction into a voice-outer chunked loop, added `Oscillator::renderBlockFast` with hoisted waveform dispatch, 32-sample EG sub-runs, sustain DCW LUT caching, and lazy REZ `k_max` divide caching, cached `PhasePlugin` `SynthParams` with `paramsDirty_`, made `PhaseEngine::syncParams` selective with a single `setDetuneAll`, cached Space FX `bpm`/`fb`, and added exact idle fast-paths. Cuts ARMv7 Cortex-A17 instruction counts by **94.6%** idle (`432.4` → `23.5`/frame), **26.9%** single voice (`1004.4` → `734.4`/frame), **30.9%** 8-voice with restrike (`4664.7` → `3222.9`/frame), and **26.4%** worst-block random params (`3842.2` → `2827.9`/frame), proven bit-identical on both ARM32 and ARM64.
- **Compatibility & tests:** UID (`PHSE`), all 36 parameter IDs/order/ranges, all 32 factory presets, and `1.0.2` saved chunks are 100% bit-identical and covered by `tests/test_banks.cpp` and `tests/test_plugin_compat.cpp`.
- **Known issue:** The MPC Sounds browser can show stale or missing preset names and may load the factory preset in that slot. Load expansion presets from Phase's own preset list instead.

## 1.0.2

- Grouped Program Mode Q-Links by column (`Tone`, `DCW Envelope`, `DCA Envelope`, `Mix`) and added the MPC Sounds-tab tile (`Plugin Skins/browser_images/soundsmode.png`).

## 1.0.1

- Reduced per-voice aged drift for a cleaner, more stable tone.

## 1.0.0

- Initial public release: CZ-derived dual-line phase-distortion polysynth (`UID: PHSE`) with 8 PD waveforms, per-cycle Wave 1 + Wave 2 alternation, Ring/Noise modulation, vibrato, dual-tap stereo BBD chorus, diffused stereo Space FX, 32 factory presets, and 2-tab 1280×628 touchscreen UI.
