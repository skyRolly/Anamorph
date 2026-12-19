#pragma once

namespace mono_maker_reprepare_tests
{
constexpr int frames = 128;
constexpr double originalRate = 96000.0;
constexpr double reducedRate = 44100.0;
constexpr float highCutoff = 30000.0f;
constexpr float reducedCeiling = 19845.0f;
constexpr float leftInput = 0.125f;

static juce::AudioBuffer<float> inputBlock()
{
    juce::AudioBuffer<float> input (2, frames);
    std::fill_n (input.getWritePointer (0), frames, leftInput);
    std::fill_n (input.getWritePointer (1), frames, -0.0625f);
    return input;
}

static bool matchesAudibleReference (const juce::AudioBuffer<float>& actual,
                                     const juce::AudioBuffer<float>& expected)
{
    for (int channel = 0; channel < 2; ++channel)
    {
        const auto* reference = expected.getReadPointer (channel);
        if (! std::all_of (reference, reference + frames, [] (float sample) { return std::isfinite (sample); })
            || std::memcmp (actual.getReadPointer (channel), reference, frames * sizeof (float)) != 0)
            return false;
    }
    return ! juce::exactlyEqual (expected.getSample (0, 0), leftInput);
}

static void compareFirstBlock (anamorph::MonoMaker& subject, anamorph::MonoMaker& reference, const char* description)
{
    auto actual = inputBlock();
    auto expected = inputBlock();
    const bool actualFault = subject.process (actual.getWritePointer (0), actual.getWritePointer (1), frames);
    const bool expectedFault = reference.process (expected.getWritePointer (0), expected.getWritePointer (1), frames);
    check (! actualFault && ! expectedFault && matchesAudibleReference (actual, expected), description);
}

static void directReprepare()
{
    juce::ScopedNoDenormals noDenormals;
    const float nan = std::numeric_limits<float>::quiet_NaN();
    for (const float requested : { 20.0f, 350.0f, 500.0f, reducedCeiling, highCutoff, nan })
    {
        std::printf ("  Direct cutoff request: %.0f Hz\n", static_cast<double> (requested));
        anamorph::MonoMaker subject, reference;
        subject.prepare (originalRate, frames);
        subject.setFrequency (std::isfinite (requested) ? requested : highCutoff);
        subject.snapToTargets();
        auto warmup = inputBlock();
        check (! subject.process (warmup.getWritePointer (0), warmup.getWritePointer (1), frames),
               "Mono Maker prepare premise: the original rate processes the cutoff");
        subject.setFrequency (requested);

        subject.prepare (reducedRate, frames);
        reference.prepare (reducedRate, frames);
        reference.setFrequency (std::isfinite (requested) ? std::min (requested, reducedCeiling) : reducedCeiling);
        reference.snapToTargets();
        compareFirstBlock (subject, reference,
                           "Mono Maker re-prepare matches a fresh owner at the legal new-rate cutoff");

        subject.prepare (originalRate, frames);
        reference.prepare (originalRate, frames);
        compareFirstBlock (subject, reference,
                           "Mono Maker rate increase keeps the bounded cutoff without a new request");
    }
}

static void engineReprepare()
{
    for (const float requested : { 20.0f, 500.0f, highCutoff })
    {
        std::printf ("  Engine cutoff request: %.0f Hz\n", static_cast<double> (requested));
        auto subject = std::make_unique<anamorph::AnamorphEngine>();
        auto reference = std::make_unique<anamorph::AnamorphEngine>();
        anamorph::EngineParameters parameters;
        parameters.monoMakerEnable = true;
        parameters.monoMakerFreq = requested;
        parameters.mix = .5f;
        subject->primeParameters (parameters);
        subject->prepare (originalRate, frames);
        auto warmup = inputBlock();
        subject->process (warmup);
        subject->prepare (reducedRate, frames);

        parameters.monoMakerFreq = std::min (requested, reducedCeiling);
        reference->primeParameters (parameters);
        reference->prepare (reducedRate, frames);
        auto actual = inputBlock();
        auto expected = inputBlock();
        subject->process (actual);
        reference->process (expected);
        check (matchesAudibleReference (actual, expected),
               "Engine re-prepare matches the equivalent fresh Mono Maker snapshot on the first block");
    }
}

static void run()
{
    std::puts ("Mono Maker re-prepare across a sample-rate change");
    directReprepare();
    engineReprepare();
}
}
