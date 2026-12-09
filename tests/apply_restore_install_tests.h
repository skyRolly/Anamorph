#pragma once

namespace match_recovery_apply_tests
{
struct MatchInstallFence
{
    using type = std::atomic<std::uint64_t> Engine::*;
    friend type member (MatchInstallFence);
};
template struct Access<MatchInstallFence, &Engine::matchInstallFence>;
}

namespace apply_restore_install_tests
{
using match_recovery_apply_tests::ProcessorFixture;
using apply_adoption_authority_tests::ParkedRestore;

struct Project
{
    juce::MemoryBlock bytes;
    float width;
};

static Project makeProject (float width, float output)
{
    ProcessorFixture author;
    author.set (pid::width, width);
    author.set (pid::outputGain, output);
    return { author.snapshot().bytes, author.raw (pid::width) };
}

static void loadProject (AnamorphAudioProcessor& processor, const Project& project)
{
    processor.setStateInformation (project.bytes.getData(), static_cast<int> (project.bytes.getSize()));
}

static void staleTailAfterLaterSoundInstall (const Project& a, const Project& b)
{
    ProcessorFixture f;
    auto& p = f.processor;
    std::thread first ([&] { loadProject (p, a); });
    first.join(); // Two serialized host entries, with an A tail still to adopt on M.

    ParkedRestore next;
    std::uint32_t aVisit = 0;
    bool bInstalled = false;
    p.seams.beforeRestorePut = [&] { next.parkOnHost(); };
    p.seams.beforeRestoreMatchPublication = [&]
    {
        // The older tail has already checked its own marker, generation and
        // sound token. B installs different sound without publishing its handoff.
        aVisit = p.currentApplyVisitForTesting();
        next.worker = std::thread ([&] { loadProject (p, b); });
        bInstalled = next.waitForEntry();
    };
    p.pollUndoCoalesce();
    p.seams.beforeRestoreMatchPublication = nullptr;
    check (aVisit != 0 && bInstalled && p.abActiveSlot() == 0
               && juce::exactlyEqual (f.raw (pid::width), b.width),
           "Apply restore fence: B installed different sound after A passed the tail ownership checks");

    f.render (.075f);
    check (juce::exactlyEqual (f.engine.getAdoptedParameters().width, b.width)
               && f.engine.getMatchPublication().visit == 0
               && f.refused (0, "superseded-restore-tail", false),
           "Apply restore fence: B may play while the superseded A tail cannot authorize B or produce an Apply");
    next.releaseAndJoin();
    p.seams.beforeRestorePut = nullptr;

    p.pollUndoCoalesce();
    const auto bVisit = p.currentApplyVisitForTesting();
    check (bVisit > aVisit && f.engine.getMatchPublication().visit == 0
               && f.refused (0, "winning-restore-before-audio", false),
           "Apply restore fence: settling B metadata cannot undo the refusal or authorize B without audio");
    f.silence();
    check (p.abActiveSlot() == 0 && juce::exactlyEqual (f.engine.getAdoptedParameters().width, b.width)
               && f.engine.getMatchPublication().visit == bVisit && f.appliedOnce(),
           "Apply restore fence: only a fresh click after B sound, metadata and valid audio applies once");
}

static void snapshotBoundaries (const Project& a, const Project& b)
{
    enum Boundary { beforeRead, insideBeforeRead, insideAfterRead, afterRead };
    for (const auto boundary : { beforeRead, insideBeforeRead, insideAfterRead, afterRead })
    {
        ProcessorFixture f;
        auto& p = f.processor;
        loadProject (p, a);
        f.silence();
        const auto aVisit = p.currentApplyVisitForTesting();
        check (aVisit != 0 && f.engine.getMatchPublication().visit == aVisit
                   && juce::exactlyEqual (f.engine.getAdoptedParameters().width, a.width),
               "Apply restore fence: A has a proven sound and authority before the scheduled B install");

        ParkedRestore next;
        bool bInstalled = false;
        p.seams.beforeRestorePut = [&] { next.parkOnHost(); };
        const auto startB = [&]
        {
            next.worker = std::thread ([&] { loadProject (p, b); });
            bInstalled = next.waitForEntry();
        };

        if (boundary == beforeRead) startB();
        f.engine.setParametersFrom ([&]
        {
            if (boundary == insideBeforeRead) startB();
            const auto actual = p.readEngineSnapshot();
            if (boundary == insideAfterRead) startB();
            return actual;
        });
        if (boundary == afterRead) startB();
        juce::AudioBuffer<float> audio (2, ProcessorFixture::frames);
        audio.clear();
        f.engine.process (audio);

        const float expectedWidth = (boundary == beforeRead || boundary == insideBeforeRead) ? b.width : a.width;
        check (bInstalled && juce::exactlyEqual (f.raw (pid::width), b.width)
                   && juce::exactlyEqual (f.engine.getAdoptedParameters().width, expectedWidth)
                   && f.engine.getMatchPublication().visit == 0
                   && f.refused (0, "restore-fence-snapshot-boundary", false),
               "Apply restore fence: pre-read, mid-read and post-read installs suppress authority without vetoing the DSP read");

        next.releaseAndJoin();
        p.seams.beforeRestorePut = nullptr;
        p.pollUndoCoalesce();
        f.silence();
        const auto bVisit = p.currentApplyVisitForTesting();
        check (bVisit > aVisit && f.engine.getMatchPublication().visit == bVisit
                   && juce::exactlyEqual (f.engine.getAdoptedParameters().width, b.width) && f.appliedOnce(),
               "Apply restore fence: after each boundary B earns authority on actual DSP input and a valid pass");
    }
}

static void standaloneAndInvalidDecode (const Project& project)
{
    for (bool offThread : { false, true })
    {
        ProcessorFixture f;
        auto& p = f.processor;
        f.silence();
        const auto first = p.currentApplyVisitForTesting();
        if (offThread)
        {
            std::thread restore ([&] { loadProject (p, project); });
            restore.join();
            p.pollUndoCoalesce();
        }
        else
            loadProject (p, project);

        const auto installed = p.currentApplyVisitForTesting();
        check (installed > first && f.engine.getMatchPublication().visit == first
                   && f.refused (0, "standalone-restore-not-played", false),
               "Apply restore fence: a standalone valid restore awaits its own rendered snapshot");

        f.silence();
        const std::array<char, 4> malformed { 'n', 'o', 'p', 'e' };
        const auto reject = [&] { p.setStateInformation (malformed.data(), static_cast<int> (malformed.size())); };
        if (offThread)
        {
            std::thread invalid (reject);
            invalid.join();
        }
        else
            reject();
        f.render();
        check (p.currentApplyVisitForTesting() == installed && f.engine.getMatchPublication().visit == installed
                   && juce::exactlyEqual (f.engine.getAdoptedParameters().width, project.width) && f.appliedOnce(),
               "Apply restore fence: malformed input never replaces a standalone settled installation");
    }
}

static void installVersionSaturation (const Project& a, const Project& b)
{
    ProcessorFixture f;
    auto& p = f.processor;
    auto& fence = f.engine.*member (match_recovery_apply_tests::MatchInstallFence {});
    constexpr unsigned versionShift = 33;
    constexpr auto limit = ~std::uint64_t { 0 } >> versionShift;
    constexpr auto ready = std::uint64_t { 1 } << 32;
    fence.store (((limit - 2) << versionShift) | ready | p.currentApplyVisitForTesting());

    loadProject (p, a);
    f.silence();
    const auto installed = p.currentApplyVisitForTesting();
    check (installed != 0 && f.engine.getMatchPublication().visit == installed
               && (fence.load() >> versionShift) == limit - 1,
           "Apply restore fence: the last nonterminal install version remains usable");

    loadProject (p, b);
    f.silence();
    check (juce::exactlyEqual (f.engine.getAdoptedParameters().width, b.width)
               && fence.load() == (limit << versionShift) && f.engine.getMatchPublication().visit == 0
               && f.refused (0, "restore-install-version-exhausted", false),
           "Apply restore fence: exhaustion keeps valid DSP adoption but cannot recycle authority");
    loadProject (p, a);
    f.visit (1);
    f.injectMeasurement (-8.f);
    f.visit (0);
    f.visit (1);
    check (fence.load() == (limit << versionShift) && f.engine.getMatchPublication().visit == 0
               && f.refused (1, "restore-install-version-exhaustion-sticks", false),
           "Apply restore fence: later restore and bulk operation cannot reopen exhausted authority");
    check (f.engine.isMatchResultMeasured() && juce::exactlyEqual (f.engine.getMatchGainDb(), -8.f),
           "Apply restore fence: completed ordinary switches own their selected Match slots after install-version exhaustion");
}

static void run()
{
    const auto a = makeProject (.625f, 8.f);
    const auto b = makeProject (1.375f, 4.f);
    staleTailAfterLaterSoundInstall (a, b);
    snapshotBoundaries (a, b);
    standaloneAndInvalidDecode (b);
    installVersionSaturation (a, b);
}
} // namespace apply_restore_install_tests
