#pragma once

namespace anamorph
{
struct EnableBlendTestAccess
{
    static float blend (float from, float to, float fraction) noexcept
    {
        return AnamorphEngine::blendMultibandEnableSample (from, to, fraction);
    }

    static const juce::AudioBuffer<float>& scratch (const AnamorphEngine& engine) { return engine.dryAlignScratch; }
};
}

namespace enable_interior_tests
{
using Engine = anamorph::AnamorphEngine;
using Factor = anamorph::OversampleFactor;
using Access = anamorph::EnableBlendTestAccess;

static void test()
{
    std::puts ("N2-09: finite Enable interior overflow");
    constexpr float max = std::numeric_limits<float>::max();
    for (const float sign : { -1.f, 1.f })
        for (const float scale : { .3f, .6f })
            for (const float b : { 0.f, .25f, .5f, .75f, 1.f })
            {
                const float from = sign * scale * max, to = -from;
                const float expected = b < .01f ? from : b > .99f ? to : scale < .5f
                    ? from + b * (to - from)
                    : static_cast<float> ((1. - double (b)) * from + double (b) * to);
                const float actual = Access::blend (from, to, b);
                // The wider midpoint is mathematical zero in both directions.
                check (juce::exactlyEqual (actual, expected), "N2-09: endpoints, ordinary bits and exceptional convex result");
            }
    check (! std::isfinite (Access::blend (.5f, std::numeric_limits<float>::infinity(), .5f)),
           "N2-09: an invalid operand is not classified as finite overflow");

    juce::ScopedNoDenormals noDenormals;
    constexpr int block = 128;
    for (auto factor : { Factor::Off, Factor::x4 })
        for (bool enabling : { false, true })
        {
            anamorph::EngineParameters p;
            p.algorithm = anamorph::Algorithm::Haas;
            p.algoAmount = 0.f;
            p.mbEnable = ! enabling;
            p.mbBands = 2;
            p.mbFreqLow = 1000.f;
            p.driveDb = 6.f;
            p.mix = .4f;
            p.oversample = factor;
            auto engine = std::make_unique<Engine>();
            engine->primeParameters (p);
            engine->prepare (48000., block);
            juce::AudioBuffer<float> buffer (2, block);
            int frame = 0;
            const auto fill = [&] {
                for (int i = 0; i < block; ++i, ++frame)
                {
                    buffer.setSample (0, i, ((frame / 64) % 2 == 0 ? .49f : -.49f) * max);
                    buffer.setSample (1, i, .25f);
                }
            };
            for (int i = 0; i < 100; ++i) { fill(); engine->process (buffer); }
            p.mbEnable = enabling;
            engine->setParameters (p);
            int invalidAligned = 0, zeroL = 0, zeroR = 0;
            for (int k = 0; k < 8; ++k)
            {
                fill();
                engine->process (buffer);
                const auto& aligned = Access::scratch (*engine);
                for (int i = 0; i < block; ++i)
                {
                    invalidAligned += ! std::isfinite (aligned.getSample (0, i));
                    zeroL += juce::exactlyEqual (buffer.getSample (0, i), 0.f);
                    zeroR += juce::exactlyEqual (buffer.getSample (1, i), 0.f);
                }
            }
            std::printf ("  N2-09 OS %d Enable %d: %d invalid aligned Left, %d/%d final zeros\n",
                         1 << static_cast<int> (factor), enabling, invalidAligned, zeroL, zeroR);
            // Read this stage before drawing a conclusion about final output.
            // The later Mix Dry-source interpolation has different operands.
            check (invalidAligned == 0 && zeroR == 0,
                   "N2-09: reachable Enable transition keeps aligned Dry and the peer finite");
        }
}
}
