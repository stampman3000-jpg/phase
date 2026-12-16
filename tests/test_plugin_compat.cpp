// Phase — VST state and factory bank compatibility.
// Copyright (C) 2026 Stampman3000 — GNU General Public License v3.0 or later.

#include "mpc_vst2_abi.h"

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <thread>
#include <vector>

namespace {

namespace fs = std::filesystem;
using Chunk = std::vector<char>;
constexpr auto uid = 0x50485345; // PHSE
constexpr int factoryCount = 32;

void require (bool ok, const std::string& message)
{
    if (ok) return;
    std::cerr << "FAIL: " << message << '\n';
    std::exit (1);
}

VstIntPtr host (AEffect*, VstInt32 op, VstInt32, VstIntPtr, void*, float)
{
    return op == audioMasterVersion ? kVstVersion : 0;
}

struct Session
{
    void* library;
    AEffect* effect;

    explicit Session (const char* path)
    {
        library = dlopen (path, RTLD_NOW | RTLD_LOCAL);
        if (! library)
            require (false, dlerror());
        auto entry = reinterpret_cast<AEffect* (*)(audioMasterCallback)> (dlsym (library, "VSTPluginMain"));
        require (entry != nullptr, "missing VSTPluginMain");
        effect = entry (host);
        require (effect != nullptr, "VSTPluginMain returned null");
        dispatch (effOpen);
        // MPC restores projects before prepare. Keeping the worker idle also
        // makes comparison of all four saved telemetry fields deterministic.
    }

    ~Session()
    {
        dispatch (effClose);
        dlclose (library);
    }

    VstIntPtr dispatch (VstInt32 op, VstIntPtr value = 0, void* ptr = nullptr, VstInt32 index = 0, float opt = 0.0f)
    {
        return effect->dispatcher (effect, op, index, value, ptr, opt);
    }

    Chunk save()
    {
        void* data = nullptr;
        const auto size = dispatch (effGetChunk, 0, &data);
        require (data && size > 0, "could not read VST chunk");
        const auto* bytes = static_cast<const char*> (data);
        return {bytes, bytes + size};
    }

    void load (const Chunk& chunk)
    {
        require (dispatch (effSetChunk, chunk.size(), const_cast<char*> (chunk.data())) == 1,
                 "could not restore VST chunk");
    }

    void edit()
    {
        effect->setParameter (effect, 0, 0.713456f);
        effect->setParameter (effect, 5, 0.73f);
        effect->setParameter (effect, 30, 0.42f);
        effect->setParameter (effect, 34, 0.456f);
    }
};

void checkIdentity (Session& s, int version)
{
    char name[64] = {}, vendor[64] = {};
    s.dispatch (effGetEffectName, 0, name);
    s.dispatch (effGetVendorString, 0, vendor);
    require (std::string (name) == "Phase" && std::string (vendor) == "Stampman3000", "identity changed");
    require (s.effect->uniqueID == uid && s.effect->version == version, "unexpected VST UID or version");
    require (s.effect->numInputs == 0 && s.effect->numOutputs == 2 && s.effect->numParams == 36,
             "channel or parameter count changed");
    for (int i = 0; i < 36; ++i)
        require ((s.dispatch (effCanBeAutomated, 0, nullptr, i) != 0) == (i < 32), "automation flag changed");
}

void writeChunk (const fs::path& path, const Chunk& chunk)
{
    std::ofstream stream (path, std::ios::binary);
    stream.write (chunk.data(), chunk.size());
    require (bool (stream), "could not write " + path.string());
}

void capture (const char* library, const fs::path& directory)
{
    fs::create_directories (directory);
    Session old (library);
    checkIdentity (old, 1003);
    require (old.effect->numPrograms >= factoryCount, "legacy factory programs missing");
    writeChunk (directory / "startup.chunk", old.save());
    std::ofstream names (directory / "programs.txt");
    for (int i = 0; i < old.effect->numPrograms; ++i)
    {
        char name[64] = {};
        require (old.dispatch (effGetProgramNameIndexed, 0, name, i) != 0, "legacy program name missing");
        names << name << '\n';
        old.dispatch (effSetProgram, i);
        writeChunk (directory / (std::to_string (i) + ".chunk"), old.save());
    }
    old.dispatch (effSetProgram, 15);
    old.edit();
    const auto user = old.save();
    writeChunk (directory / "user.chunk", user);
    old.load (user);
    old.dispatch (effSetProgram, 0);
    require (old.save() == user, "released 500 ms guard did not protect the chunk");
    std::this_thread::sleep_for (std::chrono::milliseconds (550));
    old.dispatch (effSetProgram, 0);
    require (old.save() != user, "released guard blocked the program change after 500 ms");
    std::cout << "PASS  captured startup and " << old.effect->numPrograms
              << " programs from 1.0.3 and confirmed the released 500 ms guard (" << user.size()
              << " bytes per chunk)\n";
}

Chunk readChunk (const fs::path& path)
{
    std::ifstream stream (path, std::ios::binary);
    require (bool (stream), "could not open " + path.string());
    return {std::istreambuf_iterator<char> (stream), std::istreambuf_iterator<char>()};
}

std::vector<float> render (Session& session)
{
    constexpr int frames = 128, blocks = 192;
    session.dispatch (effSetSampleRate, 0, nullptr, 0, 44100.0f);
    session.dispatch (effSetBlockSize, frames);
    session.dispatch (effMainsChanged, 1);
    session.dispatch (effStartProcess);
    std::vector<float> audio (2 * frames * blocks);
    for (int block = 0; block < blocks; ++block)
    {
        if (block == 0 || block == 96)
        {
            VstMidiEvent midi[2] = {};
            VstEvents events = {};
            events.numEvents = 2;
            for (int i = 0; i < 2; ++i)
            {
                midi[i].type = kVstMidiType;
                midi[i].byteSize = sizeof (VstMidiEvent);
                midi[i].deltaFrames = 11 * i;
                midi[i].midiData[0] = static_cast<char> (block == 0 ? 0x90 : 0x80);
                midi[i].midiData[1] = static_cast<char> (48 + 12 * i);
                midi[i].midiData[2] = 100;
                events.events[i] = reinterpret_cast<VstEvent*> (&midi[i]);
            }
            session.dispatch (effProcessEvents, 0, &events);
        }
        float* output[] = {audio.data() + 2 * frames * block, audio.data() + frames * (2 * block + 1)};
        session.effect->processReplacing (session.effect, nullptr, output, frames);
    }
    session.dispatch (effStopProcess);
    session.dispatch (effMainsChanged, 0);
    for (auto sample : audio)
        require (std::isfinite (sample), "non-finite render output");
    return audio;
}

void verify (const char* library, const fs::path& chunks, const char* legacy)
{
    Session candidate (library);
    checkIdentity (candidate, 1100);
    char slot[64] = {};
    candidate.dispatch (effGetProgramName, 0, slot);
    require (candidate.effect->numPrograms == 1 && std::string (slot) == "Default",
             "expected only the SDK's Default program slot");
    const auto startup = candidate.save();
    require (startup == readChunk (chunks / "0.chunk"), "startup differs from the first factory XPL");
    char display[64] = {};
    candidate.dispatch (effGetParamDisplay, 0, display, 23);
    require (std::string (display) == "+8%", "L2 Env Offset lost its percent sign");
    candidate.effect->setParameter (candidate.effect, 1, 0.0f);  // L1
    candidate.effect->setParameter (candidate.effect, 28, 1.0f); // Mono
    candidate.dispatch (effGetParamDisplay, 0, display, 34);
    require (std::string (display) == "L1 | V:0/1", "status must show line mode and voice usage");

    for (int i = 0; i < factoryCount; ++i)
    {
        const auto chunk = readChunk (chunks / (std::to_string (i) + ".chunk"));
        candidate.load (chunk);
        require (candidate.save() == chunk, "factory XPL round trip changed chunk " + std::to_string (i));
    }
    std::cout << "PASS  startup and 32 factory XPLs round-trip (" << startup.size() << " bytes per chunk)\n";

    candidate.load (startup);
    candidate.edit();
    const auto edited = candidate.save();
    candidate.load (edited);
    candidate.dispatch (effSetProgram, 0);
    require (candidate.save() == edited, "immediate program selection changed edited state");
    std::this_thread::sleep_for (std::chrono::milliseconds (550));
    candidate.dispatch (effSetProgram, 0);
    require (candidate.save() == edited, "late program selection changed edited state");
    std::cout << "PASS  program changes immediately and after 500 ms leave restored state intact\n";

    if (! legacy)
        return;

    Session released (legacy);
    checkIdentity (released, 1003);
    require (released.save() == startup, "startup differs from 1.0.3");
    const int compared = released.effect->numPrograms;
    require (compared >= factoryCount, "legacy factory programs are missing");
    for (int i = 0; i < compared; ++i)
    {
        Session old (legacy);
        const auto fixture = chunks / (std::to_string (i) + ".chunk");
        require (fs::is_regular_file (fixture), "missing XPL chunk for legacy program " + std::to_string (i));
        old.dispatch (effSetProgram, i);
        const auto saved = old.save();
        require (saved == readChunk (fixture), "XPL differs from legacy program " + std::to_string (i));

        old.edit();
        const auto user = old.save();
        Session restored (library);
        restored.dispatch (effSetProgram, i); // MPC project restore order.
        restored.load (user);
        require (restored.save() == user, "project state changed at legacy slot " + std::to_string (i));
        restored.dispatch (effSetProgram, 0); // Older Sounds browser follow-up.
        require (restored.save() == user, "post-chunk program selection changed state");
        old.dispatch (effSetProgram, i);
        restored.load (saved);
        const auto oldAudio = render (old);
        const auto newAudio = render (restored);
        require (std::memcmp (oldAudio.data(), newAudio.data(), oldAudio.size() * sizeof (float)) == 0,
                 "render samples differ from legacy program " + std::to_string (i));
    }

    std::cout << "PASS  " << compared << " legacy programs, edited project chunks and stereo float renders "
              << "match byte for byte\n";
}

} // namespace

int main (int argc, char** argv)
{
    if (argc == 4 && std::string (argv[1]) == "--capture")
        capture (argv[2], argv[3]);
    else if (argc == 3 || argc == 4)
        verify (argv[1], argv[2], argc == 4 ? argv[3] : nullptr);
    else
        require (false, "usage: test_plugin_compat [--capture] LIBRARY CHUNKS [LEGACY_LIBRARY]");
}
