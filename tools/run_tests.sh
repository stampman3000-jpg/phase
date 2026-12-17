#!/bin/bash
# Phase DSP, preset conversion, legacy state and SDK host validation.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MPC_SDK="${MPC_SDK:-}"
export PYTHONDONTWRITEBYTECODE=1
TMP="$ROOT/build_tests"
mkdir -p "$TMP"

echo "== Q-Link map validation =="
python3 "$ROOT/tests/test_qlinks.py"

echo "== Legacy bank reader unit tests =="
clang++ -std=c++17 -O2 -Wall -Wextra "$ROOT/tests/test_banks.cpp" -o "$TMP/test_banks"
"$TMP/test_banks" "$ROOT/tests/fixtures"

echo "== Phase distortion, envelopes, Space FX and 32 factory sounds =="
clang++ -std=c++17 -O3 -Wall -Wextra "$ROOT/tests/test_phase.cpp" -o "$TMP/test_phase"
"$TMP/test_phase"

echo "== Desktop CPU benchmark =="
clang++ -std=c++17 -O3 -Wall -Wextra "$ROOT/tests/bench_phase.cpp" -o "$TMP/bench_phase"
"$TMP/bench_phase"

if [ -n "$MPC_SDK" ]; then
    if [ "$(uname -s)" = Darwin ]; then
        native="$ROOT/plugins/phase/build/native/phase.dylib"
    else
        native="$ROOT/plugins/phase/build/native/phase.so"
    fi
    if [ ! -f "$native" ] || [ ! -x "$MPC_SDK/.sdk-tools/host_sim" ]; then
        echo "Build Phase with tools/build_all.sh before running the SDK integration tests." >&2
        exit 1
    fi

    echo "== Offline converter and VST chunk compatibility =="
    clang++ -std=c++17 -O2 -Wall -Wextra -pthread -I "$MPC_SDK/framework" \
        "$ROOT/tests/test_plugin_compat.cpp" -o "$TMP/test_plugin_compat"
    MPC_SDK="$MPC_SDK" python3 "$ROOT/tests/test_presets.py" "$TMP/test_plugin_compat"
    MPC_SDK="$MPC_SDK" python3 "$ROOT/tests/test_bank_to_xpl.py"

    echo "== Official Akai SDK host_sim verification =="
    "$MPC_SDK/.sdk-tools/host_sim" "$native" test --wav "$TMP/phase_test.wav"
fi
