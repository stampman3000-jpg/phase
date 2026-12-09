// Phase — Plugin compatibility, 1.0.2 chunk load, and 500 ms post-chunk guard tests.
// Copyright (C) 2026 Stampman3000 — GNU General Public License v3.0 or later.

#include "../plugins/phase/src/PhasePlugin.cpp"

#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {

void require (bool ok, const char* msg)
{
    if (ok) return;
    std::fprintf (stderr, "FAIL: %s\n", msg);
    std::exit (1);
}

VstIntPtr hostCallback (AEffect*, VstInt32 opcode, VstInt32, VstIntPtr, void*, float)
{
    if (opcode == audioMasterVersion) return kVstVersion;
    return 0;
}

struct Session
{
    AEffect* fx = nullptr;

    Session()
    {
        fx = VSTPluginMain (hostCallback);
        require (fx != nullptr, "VSTPluginMain returned null");
        dispatch (effOpen, 0, 0);
        dispatch (effSetSampleRate, 0, 0, nullptr, 44100.0f);
        dispatch (effSetBlockSize, 0, 128);
        dispatch (effMainsChanged, 0, 1);
    }

    ~Session()
    {
        if (fx != nullptr)
        {
            dispatch (effMainsChanged, 0, 0);
            dispatch (effClose, 0, 0);
        }
    }

    VstIntPtr dispatch (VstInt32 opcode, VstInt32 index = 0, VstIntPtr value = 0, void* ptr = nullptr, float opt = 0.0f)
    {
        return fx->dispatcher (fx, opcode, index, value, ptr, opt);
    }
};

// Build an exact v1.0.2 MPCP v2 chunk from parameter IDs, plain values, and normalised values.
std::vector<uint8_t> buildV102Chunk (const std::vector<std::string>& ids,
                                     const std::vector<float>& plain,
                                     const std::vector<float>& norm)
{
    std::vector<uint8_t> out;
    auto putU32 = [&out] (uint32_t v) {
        for (int i = 0; i < 4; ++i) out.push_back ((uint8_t) (v >> (8 * i)));
    };
    auto putF32 = [&out] (float f) {
        uint32_t v = 0;
        std::memcpy (&v, &f, 4);
        for (int i = 0; i < 4; ++i) out.push_back ((uint8_t) (v >> (8 * i)));
    };
    out.push_back ('M'); out.push_back ('P'); out.push_back ('C'); out.push_back ('P');
    putU32 (2);
    putU32 ((uint32_t) ids.size());
    for (size_t i = 0; i < ids.size(); ++i)
    {
        out.push_back ((uint8_t) ids[i].size());
        for (char c : ids[i]) out.push_back ((uint8_t) c);
        putF32 (plain[i]);
        putF32 (norm[i]);
    }
    putU32 (0); // extra state size = 0 in v1.0.2
    return out;
}

} // namespace

int main()
{
    static const std::vector<std::string> kExpectedParamIds = {
        "volume",
        "line_mode", "l1_wave1", "l1_wave2", "mod_mode",
        "dcw_timbre", "dcw_att", "dcw_dec", "dcw_sus",
        "dca_att", "dca_dec", "dca_sus", "dca_rel",
        "dcw_rel", "chorus", "dcw_env",
        "l2_wave1", "l2_wave2", "l2_oct", "l2_semi",
        "l2_fine", "l2_mix", "l2_dcw", "l2_env_ofs",
        "pitch_env", "pitch_dec", "vib_rate", "vib_depth",
        "voice_mode", "glide", "space_send", "space_decay",
        "meter_l", "meter_r", "stat_info", "stat_wave"
    };

    // 1. UID, parameter count, parameter IDs and order
    {
        Session s;
        require (s.fx->uniqueID == (VstInt32) MPC_FOURCC ('P', 'H', 'S', 'E'), "UID must stay PHSE");
        require (s.fx->numParams == (VstInt32) kExpectedParamIds.size(), "param count must stay 36");

        auto* plugin = static_cast<phase::PhasePlugin*> (mpc::detail::self (s.fx));
        require (plugin != nullptr, "plugin pointer null");
        for (size_t i = 0; i < kExpectedParamIds.size(); ++i)
        {
            const auto& pr = plugin->param ((int) i);
            require (pr.id == kExpectedParamIds[i], "parameter ID or order changed");
            require (pr.automatable == (i < 32), "parameter automatable flag changed");
        }
        std::puts ("PASS  UID (PHSE), 36 parameter IDs, order, and automatable flags unchanged");
    }

    // 2. Factory preset count (at least 32), order, names, and exact parameter values
    {
        Session s;
        int factoryCount = 0;
        const phase::PhasePreset* fp = phase::factoryPresets (factoryCount);
        require (factoryCount == 32, "factoryPresets count must be 32");
        require (s.fx->numPrograms >= 32, "plugin must expose at least 32 factory programs");

        auto* plugin = static_cast<phase::PhasePlugin*> (mpc::detail::self (s.fx));
        for (int i = 0; i < factoryCount; ++i)
        {
            char nameBuf[64] = {};
            s.dispatch (effGetProgramNameIndexed, i, 0, nameBuf);
            require (std::strncmp (nameBuf, fp[i].name, 23) == 0, "factory preset name or order changed");

            s.dispatch (effSetProgram, 0, i);
            require (std::fabs (plugin->get (phase::P_VOLUME) - fp[i].p.volume * 100.0f) < 1e-3f, "factory preset volume mismatch");
            require (std::fabs (plugin->get (phase::P_DCW_TIMBRE) - fp[i].p.dcwTimbre * 100.0f) < 1e-3f, "factory preset dcwTimbre mismatch");
            require (std::fabs (plugin->get (phase::P_L2_OCT) - (float) (fp[i].p.l2Oct + 2)) < 1e-3f, "factory preset l2Oct mismatch");
            require (std::fabs (plugin->get (phase::P_SPACE_SEND) - fp[i].p.spaceSend * 100.0f) < 1e-3f, "factory preset spaceSend mismatch");
        }
        std::puts ("PASS  All 32 factory presets unchanged in order, name, and parameter values");
    }

    // 3. v1.0.2 saved chunk loads identically + 500 ms post-effSetChunk effSetProgram guard
    {
        Session src;
        src.dispatch (effSetProgram, 0, 15); // Fat Rez Bass
        auto* srcP = static_cast<phase::PhasePlugin*> (mpc::detail::self (src.fx));
        // Tweak a couple of params as a user edit
        src.fx->setParameter (src.fx, phase::P_DCW_TIMBRE, 0.73f);
        src.fx->setParameter (src.fx, phase::P_CHORUS, 0.61f);
        src.fx->setParameter (src.fx, phase::P_SPACE_SEND, 0.42f);

        std::vector<float> expectedPlain (kExpectedParamIds.size(), 0.0f);
        std::vector<float> expectedNorm (kExpectedParamIds.size(), 0.0f);
        for (size_t i = 0; i < kExpectedParamIds.size(); ++i)
        {
            expectedPlain[i] = srcP->get ((int) i);
            expectedNorm[i]  = srcP->getNormalised ((int) i);
        }

        // Synthesize an exact v1.0.2 MPCP v2 chunk
        const std::vector<uint8_t> v102Chunk = buildV102Chunk (kExpectedParamIds, expectedPlain, expectedNorm);

        // Also check effGetChunk matches byte-for-byte
        void* chunkPtr = nullptr;
        const VstIntPtr chunkSize = src.dispatch (effGetChunk, 0, 0, &chunkPtr);
        require (chunkSize == (VstIntPtr) v102Chunk.size(), "effGetChunk size differs from v1.0.2 chunk");
        require (std::memcmp (chunkPtr, v102Chunk.data(), v102Chunk.size()) == 0,
                 "effGetChunk bytes differ from v1.0.2 chunk");

        Session dst;
        dst.dispatch (effSetProgram, 0, 0); // start on Glassy Sine
        const VstIntPtr loaded = dst.dispatch (effSetChunk, 0, (VstIntPtr) v102Chunk.size(),
                                               const_cast<uint8_t*> (v102Chunk.data()));
        require (loaded == 1, "effSetChunk rejected v1.0.2 chunk");

        auto* dstP = static_cast<phase::PhasePlugin*> (mpc::detail::self (dst.fx));
        for (size_t i = 0; i < 32; ++i)
        {
            require (std::fabs (dstP->getNormalised ((int) i) - expectedNorm[i]) < 1e-6f,
                     "v1.0.2 chunk parameter did not restore identically");
        }

        // Immediate effSetProgram within 500 ms must be ignored so Sounds browser doesn't stomp state
        dst.dispatch (effSetProgram, 0, 0);
        require (std::fabs (dstP->getNormalised (phase::P_DCW_TIMBRE) - 0.73f) < 1e-5f,
                 "immediate effSetProgram stomped effSetChunk state");
        require (std::fabs (dstP->getNormalised (phase::P_SPACE_SEND) - 0.42f) < 1e-5f,
                 "immediate effSetProgram stomped space_send");

        // After 500 ms, effSetProgram must work normally again
        std::this_thread::sleep_for (std::chrono::milliseconds (550));
        dst.dispatch (effSetProgram, 0, 0);
        require (std::fabs (dstP->get (phase::P_DCW_TIMBRE) - 18.0f) < 1e-3f,
                 "effSetProgram remained blocked after 500 ms guard window");

        std::puts ("PASS  v1.0.2 chunk loads identically + 500 ms post-effSetChunk effSetProgram guard");
    }

    return 0;
}
