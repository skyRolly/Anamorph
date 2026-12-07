#pragma once

namespace crossover_reprepare_tests
{
constexpr int frames = 128;

static void input (float* left, float* right)
{
    for (int i = 0; i < frames; ++i)
    {
        left[i] = .2f * std::sin (2.5f * static_cast<float> (i));
        right[i] = .13f * std::cos (2.1f * static_cast<float> (i));
    }
}

template <typename Owner>
static auto render (Owner& owner)
{
    std::array<std::array<float, frames>, 2> out {};
    input (out[0].data(), out[1].data());
    if constexpr (std::is_same_v<Owner, anamorph::MultibandWidth>)
        owner.processBlock (out[0].data(), out[1].data(), frames);
    else
        owner.process (out[0].data(), out[1].data(), 8, frames);
    return out;
}

template <typename Owner>
static void directReprepare()
{
    for (float high : { 11000.f, 17000.f })
    {
        Owner subject, reference;
        subject.prepare (96000., frames);
        subject.setBandCount (4);
        subject.setCrossovers (220.f, 1700.f, high);
        subject.reset();
        check (juce::exactlyEqual (subject.getLiveCutoff (2), high),
               "Crossover re-prepare premise: the original rate accepts the requested split");

        subject.prepare (32000., frames);
        reference.prepare (32000., frames);
        reference.setBandCount (4);
        reference.setCrossovers (220.f, 1700.f, high);
        reference.reset();
        const float expected = std::min (high, 14400.f);
        std::printf ("  high=%.0f at 96 kHz, first 32 kHz cutoff=%.0f\n", static_cast<double> (high),
                     static_cast<double> (subject.getLiveCutoff (2)));
        check (juce::exactlyEqual (subject.getLiveCutoff (0), 220.f)
                   && juce::exactlyEqual (subject.getLiveCutoff (1), 1700.f)
                   && juce::exactlyEqual (subject.getLiveCutoff (2), expected),
               "Crossover re-prepare applies the new ceiling before processing the first sample");
        check (render (subject) == render (reference),
               "Crossover re-prepare renders the same first block as a fresh owner at the new rate");
        subject.setCrossovers (220.f, 1700.f, 9000.f);
        reference.setCrossovers (220.f, 1700.f, 9000.f);
        const auto firstGlide = render (subject);
        check (firstGlide == render (reference) && subject.getLiveCutoff (2) > 9000.f
                   && subject.getLiveCutoff (2) < expected,
               "Crossover re-prepare preserves the subsequent live glide");
    }
}

static void engineReprepare()
{
    auto subject = std::make_unique<anamorph::AnamorphEngine>();
    auto reference = std::make_unique<anamorph::AnamorphEngine>();
    anamorph::EngineParameters parameters;
    parameters.mbEnable = true;
    parameters.mbBands = 4;
    parameters.mbSolo = 8;
    parameters.mbFreqLow = 220.f;
    parameters.mbFreqMid = 1700.f;
    parameters.mbFreqHigh = 17000.f;
    parameters.mix = .5f;
    subject->primeParameters (parameters);
    subject->prepare (96000., frames);
    subject->prepare (32000., frames);
    parameters.mbFreqHigh = 14400.f;
    reference->primeParameters (parameters);
    reference->prepare (32000., frames);

    juce::AudioBuffer<float> actual (2, frames), expected (2, frames);
    input (actual.getWritePointer (0), actual.getWritePointer (1));
    expected.makeCopyOf (actual);
    subject->process (actual);
    reference->process (expected);
    check (actual.getMagnitude (0, frames) > .001f
               && std::memcmp (actual.getReadPointer (0), expected.getReadPointer (0), frames * sizeof (float)) == 0
               && std::memcmp (actual.getReadPointer (1), expected.getReadPointer (1), frames * sizeof (float)) == 0,
           "Engine prepare applies the new ceiling before the first audible Mix and Solo block");
}

static void run()
{
    std::puts ("Crossover bank re-prepare at a reduced sample rate");
    directReprepare<anamorph::MultibandWidth>();
    directReprepare<anamorph::SoloMonitor>();
    engineReprepare();
}
}
