#pragma once
// Included only in the scratch state-test host, never in a candidate branch.
// The existing fixture has established an isolated preset root and JUCE's
// message manager. Exercise actual processor prepare/process and PDC reporting.
static int ownerLatencyProbe()
{
    std::puts("sample_rate,os_combo,selected_index,prepared_latency,processed_latency,finite");
    for (double sr : {44100.0, 48000.0, 96000.0, 192000.0})
    for (int combo : {1, 2, 3, 4})
    {
        auto p = std::make_unique<AnamorphAudioProcessor>();
        p->getInternal().oversampleValue().setValue (combo);
        setPlain (*p, "algorithm", 2.0f);
        setRaw (*p, "amount", 0.5f);
        p->prepareToPlay (sr, 128);
        const int selected = p->getInternal().oversampleIndex();
        const int before = p->getLatencySamples();
        juce::AudioBuffer<float> audio (2, 128);
        juce::MidiBuffer midi;
        bool finite = true;
        for (int b = 0; b < 32; ++b)
        {
            for (int n = 0; n < 128; ++n)
            {
                const float v = .1f * std::sin ((float) (b * 128 + n) * .041f);
                audio.setSample (0, n, v); audio.setSample (1, n, v);
            }
            p->processBlock (audio, midi);
            for (int c = 0; c < 2; ++c)
                for (int n = 0; n < 128; ++n)
                    finite = finite && std::isfinite (audio.getSample (c, n));
        }
        const int after = p->getLatencySamples();
        std::printf ("%.0f,%d,%d,%d,%d,%d\n", sr, combo, selected, before, after, (int) finite);
        if (selected != combo - 1 || before != after || ! finite) return 1;
    }
    return 0;
}
