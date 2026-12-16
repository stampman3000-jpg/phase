# Phase — Phase Distortion Synthesizer for Akai MPC

Play glassy sines, resonant basses and detuned CZ-style saws from two phase-distortion lines on your MPC.

[![CI](https://github.com/stampman3000-jpg/phase/actions/workflows/ci.yml/badge.svg)](https://github.com/stampman3000-jpg/phase/actions/workflows/ci.yml)

![Phase](screenshots/phase.png)

Licensed under the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)** — see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).

## Sound & Character
Inspired by 1980s Casio CZ phase-distortion synths, Phase morphs a clean interpolated cosine core into 8 classic PD waveform families — **Saw**, **Square**, **Pulse**, **Double Sine**, **Saw-Pulse**, **Rez Saw**, **Rez Tri**, and **Rez Trap** — with per-cycle `Wave 1 + Wave 2` alternation on two independent lines.

- **Glassy Sines to Classic Saws:** A convex Casio-style DCW response keeps the lower half of the timbre sweep in warm sine, woody electric piano, and crystalline bell territory with zero buzz (`> 100 dB` sine purity), while opening smoothly into luminous 80s brass, strings, and biting 90s detuned saws at higher settings.
- **Liquid Resonant Sweeps:** Unipolar windowed-sync resonant waveforms sweep exponentially across 3.6 octaves with a frequency-aware anti-aliasing floor, giving punchy resonant basses, vocal pads, and isolated glassy attack tines.
- **Vintage Movement & Space:** Includes subtle per-voice aged-hardware calibration drift, a free-running sine + slow tape-wow vibrato LFO that glides through release tails, post-ring DCA Ring Mod, pitched LFSR phase-noise mod, dual-tap stereo BBD chorus, and a tempo-synced diffused stereo **Space FX** with true pre-delay send.
- **32 Factory Presets** in `Presets/` (listed by sound family below).
  - **Glassy Sines & Ambient Pads:** *Glassy Sine*, *Warm Tape Sine*, *Soft Sine Lead*, *Crystal Sine Pad*, *Hollow Tape Organ*, *Ambient Phase Pad*, *Fragile Glass Pad*, *Deep Drift Drone*.
  - **80s / 90s Saws, Brass, Strings & Pads:** *80s Poly Saw*, *90s Rave Saw Stab*, *80s Synthwave Saw*, *90s Detuned Lead*, *80s Brass Ens*, *Warm PD Strings*, *Velvet 1-2 Pad*.
  - **Fat PD Basses, Acid & Arps:** *Fat Rez Bass*, *Acid Rez Squelch*, *Electro Slap Bs*, *Deep Sub Pulse*, *Hollow House Bs*, *Rubber Techno Arp*.
  - **Keys, Bells & Plucked:** *Crystal Tine EP*, *Metallic Clav*, *Tubular Chimes*, *Woody Marimba*, *Bright Harpsi*, *Light Harp Pluck*.
  - **Wind, FX, Drums & Init:** *Breathy Pan Pipe*, *Sci-Fi Ring Zaps*, *Noise Wind Sweep*, *Electro Synth Tom*, *Init PD Saw*.

## Installation

Find Phase in the Plugin Manager's catalogue. For a manual install, grab the **1.0.3** zip for your MPC. [Open MPC catalogue](https://open-mpc.github.io/p/phase.html) · [Plugin Manager setup](https://open-mpc.github.io/install.html) · [Phase 1.0.3](https://github.com/stampman3000-jpg/phase/releases/tag/v1.0.3)

- **Gen1 (32-bit ARMv7)** uses `Phase-1.0.3-mpc-armv7.zip`.
- **Gen2 (64-bit AArch64)** uses `Phase-1.0.3-mpc-aarch64.zip`.

### MPC OS 3.10.1+ (Official External VST Plugins)
1. Turn on **Enable Enhancements** and **External Plugin Support** under **Preferences → Enhancements**.
2. Unzip the archive and copy `portable/Stampman3000 - VST - Phase` into `VST2 Plugins/` at the root of your SD card, USB drive or internal drive.
3. Load **Phase** from **External VST Plugins → Stampman3000**.

### MPC OS 3.9.1

Use the legacy Plugin Manager or desktop installer instructions, or follow `INSTALL.md` in the release archive. [Open MPC guide for MPC OS 3.9.1 and earlier](https://open-mpc.github.io/install.html#mpc-os-391-or-earlier)

## Mac desktop (advanced)

Use MPC Desktop 3.10.2 or later. Use the plugin folder under `portable/` in either Phase 1.1.0 catalogue ZIP. Copy the plugin folder into `MPC 3/VST2 Plugins` inside your Documents folder. The Apple silicon binaries have linker-generated ad-hoc signatures. The Intel binaries are unsigned. These builds have no Developer ID or notarization.

If macOS blocks the downloaded plugin, remove quarantine in Terminal for plugins you trust:

```sh
xattr -dr com.apple.quarantine "<your Documents folder>/MPC 3/VST2 Plugins/Stampman3000 - VST - Phase"
```

Then choose **Tools > Rescan 'External' Plugins** or restart MPC Desktop.

## Phase 1.1.0 development build

Phase now builds with Plugin Builder SDK 1.2 for standalone Gen1 and Gen2 MPCs and for Apple silicon and Intel Macs. The complete development folder shares the presets and skins across all four libraries. The installation links above still point to the published 1.0.3 release.

The touchscreen keeps both pages and the column-grouped Q-Links. Larger captions, live values and wider envelope faders make the faceplate easier to read and use. The Mac build adds a two-tab plug-in window and a compact Program Edit panel. The Sounds tile and round Track Edit icon use Phase's purple-and-green artwork.

### Factory and converted banks

The Factory bank contains 32 portable `.xpl` files in the original order, starting with `001-Factory-Glassy Sine.xpl`. The MPC loads the first file on instantiation. The plugin itself also starts with Glassy Sine.

Convert a legacy JSON pack, individual preset, or bank root offline after a native build. Copy the original JSON to a safe location before merging any converted files.

```bash
export MPC_SDK=/path/to/mpc-plugin-builder-sdk-1.2
python3 tools/convert_banks.py "/path/to/MPC Documents/Phase Banks" --out dist/phase-banks
python3 tools/convert_banks.py "/path/to/MPC Documents/Phase Banks/My Pack" --out dist/my-phase-pack
python3 tools/convert_banks.py "/path/to/My Pack.json" --out dist/my-phase-file
```

The export keeps the legacy defaults, category and selection rules. A root named `Phase Banks` or `banks` is detected automatically. Use `--banks-root` for a custom root. The export uses each folder or JSON filename as the pack name and keeps any category. Conversion begins at `100` for a typical pack. Pass multiple inputs in one invocation or use `--start` to assign distinct numbers when merging separate exports. Use a new output directory for each conversion. Copy the converted files into the plugin's `Presets/` folder to browse them alongside Factory on standalone, or use the MPC desktop preset bank locations. Keep the original JSON and any private exports outside the distributable build. [MPC host preset lookup](https://github.com/inmusic-software/mpc-sdk/blob/v1.0/features/code/plugins/docs/host-behaviour.md#state-and-presets) · [Desktop expansion bank locations](https://github.com/inmusic-software/mpc-sdk/blob/v1.0/features/formats/ui-assets/docs/images.md#banks)

Projects that saved a VST state chunk can restore that sound. Projects that saved only an old program index cannot recall the removed VST program bank. In 1.0.3 the MPC Sounds browser could show stale names or load the wrong factory slot. The new XPL files carry the sound's state directly. Sounds browser behaviour with the new bank still needs testing in MPC.

## Compatibility

Phase 1.0.3 was played on a Gen1 MPC One running MPC OS 3.10.1. Phase 1.1.0 has local SDK and host simulator results. Standalone hardware and the MPC desktop application have yet to be tested with this version.

## Controls & Parameters

Phase exposes 32 automatable parameters organized into two 1280×628 touchscreen pages with 100% 4×4 hardware Q-Link coverage.

### Page 1 — `PHASE` (Core Voice, DCW Timbre & Envelopes)

| Bank | Control | Range / Options | Description |
| :--- | :--- | :--- | :--- |
| **Bank 1 (DCO)** | `Line Mode` | `Line 1`, `Line 2`, `1 + 2`, `1 - 2` | Line routing (`1 - 2` subtracts Line 2 for hollow phase-cancelled PWM timbres) |
| | `L1 Wave 1` | `Saw`..`Rez Trap` (8) | Line 1 primary PD waveform |
| | `L1 Wave 2` | `Off`, `Saw`..`Rez Trap` (9) | Alternating second waveform per cycle on Line 1 |
| | `Mod Mode` | `Off`, `Ring Mod`, `Noise`, `Ring+N` | Post-ring DCA ring modulation & pitched LFSR phase-noise |
| **Bank 2 (DCW)** | `DCW Timbre` | `0–100%` | Live real-time phase-distortion floor / brightness |
| | `DCW Env` | `0–100%` | Live DCW envelope depth |
| | `Chorus` | `0–100%` | Dual-tap sine-LFO stereo BBD chorus |
| | `Master Vol` | `0–100%` | Output level |
| **Bank 3 (DCW EG)** | `DCW Attack` | `0–100%` (`3 ms – 6.6 s`) | DCW envelope attack |
| | `DCW Decay` | `0–100%` (`3 ms – 6.6 s`) | DCW envelope decay |
| | `DCW Sustain` | `0–100%` | DCW sustain level |
| | `DCW Release` | `0–100%` (`3 ms – 6.6 s`) | DCW release time |
| **Bank 4 (DCA EG)** | `DCA Attack` | `0–100%` (`3 ms – 6.6 s`) | Amplitude attack |
| | `DCA Decay` | `0–100%` (`3 ms – 6.6 s`) | Amplitude decay |
| | `DCA Sustain` | `0–100%` | Amplitude sustain level |
| | `DCA Release` | `0–100%` (`3 ms – 6.6 s`) | Amplitude release time |

### Page 2 — `LINE 2 / MOD` (Detune, Layering, Pitch, Vibrato & Space FX)

| Bank | Control | Range / Options | Description |
| :--- | :--- | :--- | :--- |
| **Bank 1 (L2 DCO)** | `L2 Wave 1` | `Saw`..`Rez Trap` (8) | Line 2 primary PD waveform |
| | `L2 Wave 2` | `Off`, `Saw`..`Rez Trap` (9) | Alternating second waveform per cycle on Line 2 |
| | `L2 Octave` | `-2` .. `+2` | Line 2 octave shift |
| | `L2 Semi` | `-12` .. `+12 st` | Line 2 semitone interval |
| **Bank 2 (Voice & Pitch)** | `Voice Mode` | `Poly 8`, `Poly 4`, `Mono` | Polyphony mode |
| | `L2 Fine` | `-60` .. `+60 ct` | Line 2 fine detune |
| | `Pitch Env` | `0–100%` | DCO pitch envelope depth |
| | `Pitch Dec` | `0–100%` | DCO pitch envelope decay |
| **Bank 3 (L2 Mix)** | `L2 Mix` | `0–100%` | Line 2 level / Ring Mod wet blend |
| | `L2 DCW` | `0–100%` | Line 2 DCW trim relative to Line 1 |
| | `L2 Env Ofs` | `-100%` .. `+100%` | Bipolar Line 2 envelope timing offset (snappy tine ↔ slow bloom) |
| | `Glide` | `0–100%` | Portamento time |
| **Bank 4 (Vibrato & Space)** | `Vib Rate` | `0–100%` (`0.15 – 12 Hz`) | Logarithmic vibrato & slow tape-wow rate |
| | `Vib Depth` | `0–100%` | Vibrato depth (also responds to MIDI CC 1 Mod Wheel) |
| | `Space Send` | `0–100%` | True pre-delay send into diffused stereo Space FX |
| | `Space Decay` | `0–100%` | Space feedback & ambient tail length |

## Q-Links

On the MPC One, the Q-Link button cycles four columns. In Program Mode, the four knobs follow the listed order within each bank.

1. **Tone** — DCW Timbre, DCW Env, L1 Wave 1, L1 Wave 2
2. **DCW Envelope** — Attack, Decay, Sustain, Release
3. **DCA Envelope** — Attack, Decay, Sustain, Release
4. **Mix** — Chorus, L2 Mix, L2 Env Ofs, Volume

Screen Mode follows the active tab. Version 1.1.0 preserves UID `PHSE`, all 36 parameter IDs and indices, and the original factory sounds.

## Build & Verify

Build with [Akai MPC Plugin Builder SDK v1.2](https://github.com/inmusic-software/mpc-plugin-builder-sdk/tree/v1.2) at `0e1866d2bb7d7527b4a1bde532aa754516bd0544`, Python 3.10 or later with Pillow, and Clang for the host tests and converter. The build uses the SDK's Zig toolchain.

- **Common flags** include `-std=c++17 -O2 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -ffunction-sections -fdata-sections -Wall -Wextra`.
- **Gen1** uses `-target arm-linux-gnueabihf.2.31 -mcpu=cortex_a17` and `file32: VST/phase-arm32.so`.
- **Gen2** uses `-target aarch64-linux-gnu.2.31 -mcpu=cortex_a55` and `file64: VST/phase-arm64.so`.
- **Mac** uses the SDK's `macOS-arm64` and `macOS-intel64` desktop targets with `--mac-sign none`.

```bash
export MPC_SDK=/path/to/mpc-plugin-builder-sdk-1.2
bash tools/build_all.sh
bash tools/run_tests.sh
```

The complete plugin is in `plugins/phase/build/Stampman3000 - VST - Phase/`. Skin previews are in `plugins/phase/build/preview/`. The standalone archives in `dist/` are `Phase-1.1.0-Gen1.zip` and `Phase-1.1.0-Gen2.zip`. Set `OPEN_MPC` to a checkout of the Open MPC catalogue to also make and verify the separate `Phase-1.1.0-mpc-armv7.zip` and `Phase-1.1.0-mpc-aarch64.zip` catalogue packages. Set `PHASE_LEGACY` to a preserved 1.0.3 native library when running tests to include the legacy program, saved state and audio comparisons.

## Historical desktop CPU reference for 1.0.3 (44.1 kHz, 128 frames)

| Scenario | Avg (µs) | p99 (µs) | Desktop % of 128-frame |
| :--- | ---: | ---: | ---: |
| Line 1 Only (4 voices, dry) | 6.8 µs | 18.7 µs | **0.23%** |
| Line 1 Only (8 voices, dry) | 12.9 µs | 22.9 µs | **0.44%** |
| Dual-Line 1+2 + Chorus (8 voices) | 23.3 µs | 37.6 µs | **0.80%** |
| Dual-Line + Chorus + Space FX (8 voices) | 22.4 µs | 34.4 µs | **0.77%** |
| Dual-Line Ring+Noise+Chorus+Space (8v) | 34.4 µs | 51.5 µs | **1.19%** |

## Known Limits
- **Envelopes:** Uses streamlined 4-stage ADSR envelopes (with bipolar Line 2 offset) rather than 8-stage CZ rate/level breakpoint editing.
- **SysEx:** Phase uses its own preset format. CZ SysEx import is unavailable.
- **CZ-Derived DSP:** Tuned for clean, musical playability on MPC rather than bit-exact hardware emulation; not A/B matched against a physical CZ-101.

## Credits
- **Synthesis Engine:** [CrispyZebra](https://github.com/hugelton/CrispyZebra) by Leo Kuroshita (`@kurogedelic`, GPL-3.0).
- **MPC Port, DSP Modifications, UI & Presets:** Stampman3000.
- **SDK & Packaging:** [Akai MPC Plugin Builder SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk) and [Open MPC](https://open-mpc.github.io/).

If Phase finds a place in your set, you can [buy me a coffee](https://paypal.me/johnnybarter1).

## More from Stampman3000

- **Instruments** — [Twenty](https://github.com/stampman3000-jpg/twenty) ([catalogue](https://open-mpc.github.io/p/twenty.html)), [OP3000](https://github.com/stampman3000-jpg/op3000) ([catalogue](https://open-mpc.github.io/p/op3000.html)), [Sidboy](https://github.com/stampman3000-jpg/sidboy) ([catalogue](https://open-mpc.github.io/p/sidboy.html)), [Resonator](https://github.com/stampman3000-jpg/mpc-resonator) ([catalogue](https://open-mpc.github.io/p/resonator.html))
- **Effects and recording** — [Twenty FX](https://github.com/stampman3000-jpg/twenty) ([catalogue](https://open-mpc.github.io/p/twenty-fx.html)), [Voxman](https://github.com/stampman3000-jpg/voxman) ([catalogue](https://open-mpc.github.io/p/voxman.html)), [Voxboy](https://github.com/stampman3000-jpg/voxman) ([catalogue](https://open-mpc.github.io/p/voxboy.html)), [Tributary](https://github.com/stampman3000-jpg/mpc-tributary) ([catalogue](https://open-mpc.github.io/p/tributary.html)), [Stream](https://github.com/stampman3000-jpg/mpc-stream) ([catalogue](https://open-mpc.github.io/p/stream.html)), [Recorder](https://github.com/stampman3000-jpg/mpc-recorder) ([catalogue](https://open-mpc.github.io/p/recorder.html))
- **Sequencing and clips** — [TrackBoy](https://github.com/stampman3000-jpg/trackboy) ([catalogue](https://open-mpc.github.io/p/trackboy.html)), [Groover](https://github.com/stampman3000-jpg/groover) ([catalogue](https://open-mpc.github.io/p/groover.html)), [MPC Clip Bridge](https://github.com/stampman3000-jpg/mpc-clip-bridge) ([catalogue](https://open-mpc.github.io/p/clip-bridge.html))
