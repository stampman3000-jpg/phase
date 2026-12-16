// Phase — Expansion bank loader unit tests.
// Copyright (C) 2026 Stampman3000 — GNU General Public License v3.0 or later.

#include "../tools/PhaseBankLoader.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <filesystem>
#include <unistd.h>
#include <vector>

namespace {

void require (bool ok, const char* msg)
{
    if (ok) return;
    std::fprintf (stderr, "FAIL: %s\n", msg);
    std::exit (1);
}

void write_text (const std::string& path, const std::string& body)
{
    std::ofstream f (path, std::ios::out | std::ios::binary);
    require (bool (f), "failed to write test fixture file");
    f << body;
}

std::vector<phase::BankParamSpec> make_specs()
{
    return {
        { "volume",      0.0f,  100.0f, 84.0f, true },
        { "line_mode",   0.0f,    3.0f,  2.0f, true },
        { "l1_wave1",    0.0f,    7.0f,  2.0f, true },
        { "l1_wave2",    0.0f,    8.0f,  5.0f, true },
        { "mod_mode",    0.0f,    3.0f,  0.0f, true },
        { "dcw_timbre",  0.0f,  100.0f, 22.0f, true },
        { "dcw_env",     0.0f,  100.0f, 78.0f, true },
        { "chorus",      0.0f,  100.0f, 40.0f, true },
        { "l2_oct",      0.0f,    4.0f,  2.0f, true },
        { "l2_fine",   -60.0f,   60.0f, 14.0f, true },
        { "l2_mix",      0.0f,  100.0f, 92.0f, true },
        { "voice_mode",  0.0f,    2.0f,  0.0f, true },
        { "space_send",  0.0f,  100.0f,  0.0f, true },
        { "meter_l",     0.0f,    7.0f,  0.0f, false },
    };
}

} // namespace

int main (int argc, char** argv)
{
    // Load the checked-in fixture bank under tests/fixtures
    {
        const std::string fixturesDir = (argc > 1) ? argv[1] : "tests/fixtures";
        phase::PhaseBankLoader loader (make_specs());
        loader.scanBanksDir (fixturesDir);
        require (loader.banks().size() == 1, "expected 1 bank from tests/fixtures");
        const auto& b = loader.banks()[0];
        require (b.name == "Fixture Bank", "fixture bank title mismatch");
        require (b.presets.size() == 2, "fixture bank should have 2 presets");

        require (b.presets[0].name == "Fixture Sine" && b.presets[0].category == "Keys",
                 "fixture preset 0 name/category mismatch");
        require (std::fabs (b.presets[0].values[0] - 80.0f) < 1e-5f, "base volume not applied");
        require (std::fabs (b.presets[0].values[2] - 3.0f) < 1e-5f, "l1_wave1 override not applied");
        require (std::fabs (b.presets[0].values[5] - 15.0f) < 1e-5f, "dcw_timbre override not applied");
        require (std::fabs (b.presets[0].values[8] - 3.0f) < 1e-5f, "l2_oct override not applied");
        require (std::fabs (b.presets[0].values[12] - 25.0f) < 1e-5f, "space_send override not applied");

        require (b.presets[1].category == "Misc", "Playful category was not normalized to Misc");
        require (std::fabs (b.presets[1].values[5] - 100.0f) < 1e-5f, "dcw_timbre not clamped to max 100");
        require (std::fabs (b.presets[1].values[9] - (-60.0f)) < 1e-5f, "l2_fine not clamped to min -60");
        require (std::fabs (b.presets[1].values[13] - 0.0f) < 1e-5f, "non-automatable meter_l should stay default");
    }

    // Scan explicit bank roots + skip corrupt/malformed files safely
    char temp[] = "/tmp/phase_bank_test_XXXXXX";
    require (::mkdtemp (temp) != nullptr, "could not create an isolated bank test directory");
    const std::string root = temp;
    const std::string pluginDir = root + "/VST2 Plugins/Stampman3000 - VST - Phase";
    std::filesystem::create_directories (pluginDir + "/Content/banks");
    std::filesystem::create_directories (pluginDir + "/banks");
    std::filesystem::create_directories (root + "/MPC Documents/Phase Banks");

    // Corrupt / bad files that must be skipped without crashing
    write_text (pluginDir + "/Content/banks/broken.json", "{ not valid json !!!");
    write_text (pluginDir + "/Content/banks/empty.json", "");
    write_text (pluginDir + "/Content/banks/array_root.json", "[1, 2, 3]");
    write_text (pluginDir + "/Content/banks/no_params.json", R"({"name": "Empty"})");

    // Pack 1 in Content/banks
    write_text (pluginDir + "/Content/banks/pack_a.json", R"({
        "title": "Alpha Pack",
        "base": { "volume": 75, "dcw_timbre": 30 },
        "candidates": [
            { "name": "Alpha Pad", "category": "Pad", "params": { "chorus": 65 } }
        ]
    })");

    // Pack 2 in <plugin>/banks: candidates with selective pick:true
    write_text (pluginDir + "/banks/pack_b.json", R"({
        "title": "Picked Only",
        "candidates": [
            { "name": "Picked Bass", "category": "Bass", "pick": true, "params": { "dcw_timbre": 50 } },
            { "name": "Unpicked Bass", "category": "Bass", "params": { "dcw_timbre": 10 } }
        ]
    })");

    // Pack 3 in <drive>/MPC Documents/Phase Banks: presets format with pick:false skipped
    write_text (root + "/MPC Documents/Phase Banks/pack_c.json", R"({
        "pack": "Persistent Bank",
        "presets": [
            { "name": "Kept Bell", "category": "Keys", "params": { "dcw_env": 60 } },
            { "name": "Skipped Bell", "category": "Keys", "pick": false, "params": { "dcw_env": 10 } }
        ]
    })");

    phase::PhaseBankLoader loader (make_specs());
    loader.scanBanksDir (pluginDir + "/Content/banks");
    loader.scanBanksDir (pluginDir + "/banks");
    loader.scanBanksDir (root + "/MPC Documents/Phase Banks");

    require (loader.banks().size() == 3, "expected 3 valid banks across standard locations");
    require (loader.banks()[0].name == "Alpha Pack" && loader.banks()[0].presets.size() == 1,
             "Content/banks pack mismatch");
    require (loader.banks()[1].name == "Picked Only" && loader.banks()[1].presets.size() == 1 &&
             loader.banks()[1].presets[0].name == "Picked Bass",
             "banks/ selective pick:true filtering failed");
    require (loader.banks()[2].name == "Persistent Bank" && loader.banks()[2].presets.size() == 1 &&
             loader.banks()[2].presets[0].name == "Kept Bell",
             "MPC Documents/Phase Banks scan or pick:false filtering failed");

    std::filesystem::remove_all (root);

    std::puts ("PASS  Phase bank loader tests (fixture, explicit bank roots, malformed files, clamping)");
    return 0;
}
