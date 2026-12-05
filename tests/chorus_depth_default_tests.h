#pragma once

namespace chorus_depth_default_tests
{
using Processor = AnamorphAudioProcessor;
using Presets = anamorph::PresetManager;
static constexpr float newDepth = 0.1f;

static juce::RangedAudioParameter& depth (Processor& p) { return *p.getAPVTS().getParameter (pid::chorusDepth); }

static bool atDepth (Processor& p, float wanted)
{
    auto& param = depth (p);
    return juce::exactlyEqual (param.getValue(), param.convertTo0to1 (wanted))
        && juce::exactlyEqual (p.getAPVTS().getRawParameterValue (pid::chorusDepth)->load(),
                              param.convertFrom0to1 (param.convertTo0to1 (wanted)));
}

static void setPlain (Processor& p, const char* id, float v)
{
    auto* param = p.getAPVTS().getParameter (id);
    param->setValueNotifyingHost (param->convertTo0to1 (v));
}

static void loadFactory (Processor& p, int i)
{
    auto& presets = p.getPresets();
    int completions = 0;
    const auto result = presets.load (i, [&] (bool ok) { if (ok) ++completions; });
    check (result == Presets::OpResult::completed && completions == 1
           && presets.currentIndex() == i && ! presets.isDirty(), "Chorus Depth: factory load resolves cleanly once");
}

struct DepthNotifications final : juce::AudioProcessorParameter::Listener
{
    juce::RangedAudioParameter& parameter;
    std::vector<float> values;
    int begins = 0, ends = 0;
    explicit DepthNotifications (Processor& p) : parameter (depth (p)) { parameter.addListener (this); }
    ~DepthNotifications() override { parameter.removeListener (this); }
    void parameterValueChanged (int, float v) override { values.push_back (v); }
    void parameterGestureChanged (int, bool begin) override { if (begin) ++begins; else ++ends; }

    bool only (float v) const
    {
        return values.size() <= 1 && (values.empty() || juce::exactlyEqual (values.front(), parameter.convertTo0to1 (v)))
            && begins == 0 && ends == 0;
    }
};

static juce::Slider* findDepthKnob (juce::Component& c)
{
    if (auto* slider = dynamic_cast<juce::Slider*> (&c); slider != nullptr && slider->getTitle() == "Depth") return slider;
    for (auto* child : c.getChildren())
        if (auto* found = findDepthKnob (*child)) return found;
    return nullptr;
}

static void defaultsAndFactory()
{
    auto p = std::make_unique<Processor>();
    check (atDepth (*p, newDepth) && juce::exactlyEqual (depth (*p).getDefaultValue(), newDepth),
           "Chorus Depth: fresh value and host default metadata are 10%");
    check (depth (*p).getVersionHint() == 1 && depth (*p).isAutomatable()
           && juce::exactlyEqual (depth (*p).getNormalisableRange().interval, 0.001f),
           "Chorus Depth: version, automation and step size are unchanged");
    setPlain (*p, pid::algorithm, 2.0f);
    auto editor = std::unique_ptr<juce::AudioProcessorEditor> (p->createEditor());
    auto* knob = findDepthKnob (*editor);
    check (knob != nullptr && std::abs (knob->getValue() - newDepth) < 1.0e-7
           && std::abs (knob->getDoubleClickReturnValue() - newDepth) < 1.0e-7,
           "Chorus Depth: editor initial and reset values follow the registered default");
    if (knob != nullptr)
    {
        for (const bool alt : { false, true })
        {
            setPlain (*p, pid::chorusDepth, 0.51f);
            DepthNotifications notifications (*p);
            const auto point = knob->getLocalBounds().getCentre().toFloat();
            const auto modifiers = juce::ModifierKeys::leftButtonModifier | (alt ? juce::ModifierKeys::altModifier : 0);
            const auto now = juce::Time::getCurrentTime();
            const juce::MouseEvent event { juce::Desktop::getInstance().getMainMouseSource(),
                point, juce::ModifierKeys (modifiers), 1.f, 0.f, 0.f, 0.f, 0.f, knob, knob, now, point, now, alt ? 1 : 2, false };
            if (alt) { knob->mouseDown (event); knob->mouseUp (event); }
            else     knob->mouseDoubleClick (event);
            check (atDepth (*p, newDepth) && notifications.values.size() == 1
                   && notifications.begins == 1 && notifications.ends == 1,
                   alt ? "Chorus Depth: Alt-click resets with one gesture" : "Chorus Depth: double-click resets with one gesture");
        }
    }
    p->editorBeingDeleted (editor.get());
    editor.reset();

    struct Factory { const char* name; float algorithm, amount, depth; };
    constexpr Factory expected[] {
        { "Default", 1, 0, newDepth }, { "Gentle Width", 1, .30f, newDepth },
        { "Mono To Stereo", 1, .80f, newDepth }, { "Vocal Air", 2, .40f, .28f },
        { "Synth Dimension", 3, .65f, newDepth }, { "Drum Spread", 0, .50f, newDepth },
        { "Bass Guard", 1, .45f, newDepth }, { "Tape Chorus", 2, .60f, .50f },
        { "Wide Master", 1, .28f, newDepth }, { "Super Wide", 1, 1, newDepth }
    };
    for (int i = 0; i < static_cast<int> (std::size (expected)); ++i)
    {
        const auto& e = expected[static_cast<size_t> (i)];
        for (int cycle = 0; cycle < 2; ++cycle)
        {
            setPlain (*p, pid::chorusDepth, .89f);
            loadFactory (*p, i);
            const auto live = [&] (const char* id) { return p->getAPVTS().getRawParameterValue (id)->load(); };
            check (p->getPresets().currentName() == e.name && atDepth (*p, e.depth)
                    && std::abs (live (pid::amount) - e.amount) < 1.e-6f
                    && std::abs (live (pid::algorithm) - e.algorithm) < 1.e-6f,
                   "Chorus Depth: all ten factory presets resolve with explicit overrides intact");
            if (i == 3 || i == 7)
            {
                const bool vocal = i == 3;
                check (std::abs (live (pid::chorusRate) - (vocal ? .35f : .80f)) < 1.e-6f
                       && std::abs (live (pid::width) - (vocal ? 1.05f : 1.f)) < 1.e-6f
                       && std::abs (live (pid::mix) - (vocal ? .90f : 1.f)) < 1.e-6f
                       && std::abs (live (pid::drive) - (vocal ? 0.f : 2.5f)) < 1.e-6f,
                       "Chorus Depth: Vocal Air and Tape Chorus voicings remain intact");
            }
        }
    }

    loadFactory (*p, 3);
    p->abCopyToOther();
    loadFactory (*p, 7);
    p->undo();
    check (atDepth (*p, .28f) && p->getPresets().currentName() == "Vocal Air" && ! p->getPresets().isDirty(),
           "Chorus Depth: Undo restores the copied preset's explicit depth and baseline");
    p->redo();
    check (atDepth (*p, .5f) && ! p->getPresets().isDirty(), "Chorus Depth: Redo preserves Tape Chorus at 50%");
    p->abSwitchTo (1);
    check (atDepth (*p, .28f) && ! p->getPresets().isDirty(), "Chorus Depth: copied A/B slot retains 28%");
    p->abSwitchTo (0);
    check (atDepth (*p, .5f) && ! p->getPresets().isDirty(), "Chorus Depth: original slot retains 50% after a cycle");
}

static void restore (Processor& p, const juce::ValueTree& tree)
{
    juce::MemoryBlock chunk;
    juce::AudioProcessor::copyXmlToBinary (*tree.createXml(), chunk);
    p.setStateInformation (chunk.getData(), static_cast<int> (chunk.getSize()));
}

static juce::ValueTree saved (Processor& p)
{
    juce::MemoryBlock chunk;
    p.getStateInformation (chunk);
    return juce::ValueTree::fromXml (*juce::AudioProcessor::getXmlFromBinary (chunk.getData(), static_cast<int> (chunk.getSize())));
}

static void recovery()
{
    auto p = std::make_unique<Processor>();
    loadFactory (*p, 7); // previously saved, explicit 50%
    const auto old = saved (*p);
    restore (*p, old);
    check (atDepth (*p, .5f) && ! p->getPresets().isDirty(), "Chorus Depth: complete older state retains explicit 50%");
    auto temp = Presets::presetDirectory().getNonexistentChildFile ("chorus-depth-restore", ".anamorph");
    constexpr struct Case { bool node; const char* raw; const char* plain; float session, file; } cases[] {
        { false, nullptr, nullptr, newDepth, newDepth }, { true, nullptr, nullptr, newDepth, newDepth },
        { true, nullptr, "garbage", newDepth, newDepth }, { true, nullptr, "nan", newDepth, newDepth },
        { true, "inf", "-inf", newDepth, newDepth }, { true, "0.67", "nan", .67f, newDepth },
        { true, "nan", "0.37", .37f, .37f }, { true, nullptr, "2.0", 1.f, 1.f },
        { true, "-1.0", "0.5", 0.f, .5f }, { true, nullptr, "0.5", .5f, .5f }
    };
    for (const auto& c : cases)
    {
        const auto replaceDepth = [&] (juce::ValueTree tree)
        {
            tree.removeChild (tree.getChildWithProperty ("id", pid::chorusDepth), nullptr);
            if (! c.node) return;
            juce::ValueTree field { "PARAM" };
            field.setProperty ("id", pid::chorusDepth, nullptr);
            if (c.raw != nullptr) field.setProperty ("raw", c.raw, nullptr);
            if (c.plain != nullptr) field.setProperty ("value", c.plain, nullptr);
            tree.appendChild (field, nullptr);
        };
        auto modern = old.createCopy();
        auto sound = modern.getChildWithName ("ANAMORPH");
        replaceDepth (sound);
        modern.removeProperty ("presetBaseline", nullptr); // predict from the serialized data
        auto ab = modern.getChildWithName ("AB");
        ab.setProperty ("active", 0, nullptr);
        auto b = sound.createCopy();
        ab.setProperty ("slotBParams", b.createXml()->toString(), nullptr);
        ab.removeProperty ("slotBBase", nullptr);
        for (int cycle = 0; cycle < 2; ++cycle)
        {
            for (auto tree : { modern, sound }) // modern chunk and bare APVTS legacy chunk
            {
                setPlain (*p, pid::chorusDepth, .91f);
                {
                    DepthNotifications witness (*p);
                    restore (*p, tree);
                    check (atDepth (*p, c.session) && ! p->getPresets().isDirty() && witness.only (c.session),
                           "Chorus Depth: session restore, notifications and predicted baseline agree");
                }
                const auto repaired = saved (*p);
                const auto field = repaired.getChildWithName ("ANAMORPH").getChildWithProperty ("id", pid::chorusDepth);
                check (field.isValid() && std::abs ((double) field["value"] - c.session) < 1.e-6,
                       "Chorus Depth: repaired value is serialized from live state");
                restore (*p, repaired);
                check (atDepth (*p, c.session) && ! p->getPresets().isDirty(),
                       "Chorus Depth: second restore preserves the repaired value and clean signature");
            }
            restore (*p, modern);
            p->abSwitchTo (1);
            check (atDepth (*p, c.session) && ! p->getPresets().isDirty(),
                   "Chorus Depth: readable A/B slot and its predicted baseline use the session resolver");
            p->abSwitchTo (0);
            check (atDepth (*p, c.session) && ! p->getPresets().isDirty(), "Chorus Depth: A/B cycles back cleanly");

            setPlain (*p, pid::chorusDepth, .91f);
            check (temp.replaceWithText (sound.createXml()->toString()), "Chorus Depth: write disposable preset");
            DepthNotifications witness (*p);
            const auto loaded = p->getPresets().loadFile (temp);
            if (c.node && c.plain == nullptr)
                check (loaded == Presets::OpResult::failed && atDepth (*p, .91f) && witness.values.empty(),
                       "Chorus Depth: a valueless preset node still makes the file invalid");
            else
                check (loaded == Presets::OpResult::completed && atDepth (*p, c.file)
                        && ! p->getPresets().isDirty() && witness.only (c.file),
                       "Chorus Depth: file applies plain-value rules and agrees with its baseline");
        }
    }
    check (temp.deleteFile(), "Chorus Depth: remove disposable preset");

    loadFactory (*p, 0);
    const auto user = Presets::presetDirectory().getNonexistentChildFile ("chorus-depth-new", ".anamorph");
    check (p->getPresets().saveUser (user.getFileNameWithoutExtension()) == Presets::OpResult::completed,
           "Chorus Depth: save a new user preset");
    setPlain (*p, pid::chorusDepth, .75f);
    check (p->getPresets().loadFile (user) == Presets::OpResult::completed && atDepth (*p, newDepth)
           && ! p->getPresets().isDirty(), "Chorus Depth: a newly saved preset carries 10% explicitly");
    check (user.deleteFile(), "Chorus Depth: remove newly saved preset");

    auto invalidSlot = old.createCopy();
    invalidSlot.getChildWithName ("AB").setProperty ("slotBParams", "<<< not xml", nullptr);
    restore (*p, invalidSlot);
    p->abSwitchTo (1);
    check (atDepth (*p, .5f), "Chorus Depth: an unreadable slot is seeded from the live sound");
    restore (*p, juce::ValueTree { "FOREIGN" });
    check (atDepth (*p, .5f), "Chorus Depth: an invalid session leaves the live value in place");

    auto* raw = p->getAPVTS().getRawParameterValue (pid::chorusDepth);
    for (float bad : { std::numeric_limits<float>::quiet_NaN(), std::numeric_limits<float>::infinity() })
    {
        raw->store (bad);
        DepthNotifications witness (*p);
        p->prepareToPlay (48000.0, 128);
        check (std::abs (p->getEngine().getAdoptedParameters().chorusDepth - newDepth) < 1.e-7f
               && ! std::isfinite (raw->load()) && witness.values.empty(),
               "Chorus Depth: live non-finite read uses 10% without a parameter write");
        p->releaseResources();
    }
}

static void inactiveAlgorithms()
{
    for (const int factorId : { 1, 3 }) // OS Off and 4x
    {
        auto changed = std::make_unique<Processor>();
        auto oldDefault = std::make_unique<Processor>();
        for (auto* p : { changed.get(), oldDefault.get() })
        {
            p->getInternal().oversampleValue().setValue (factorId);
            setPlain (*p, pid::amount, .65f);
        }
        setPlain (*oldDefault, pid::chorusDepth, .5f);
        for (auto* p : { changed.get(), oldDefault.get() }) p->prepareToPlay (48000.0, 128);

        constexpr struct Step { int algorithm, dimMode; } sequence[] {
            { 1, 1 }, { 0, 1 }, { 3, 0 }, { 3, 1 }, { 3, 2 }, { 3, 3 }, { 2, 3 }, { 3, 3 }, { 3, 3 }, { 1, 1 }
        };
        juce::AudioBuffer<float> a (2, 128), b (2, 128);
        juce::MidiBuffer midi;
        int time = 0, previousAlgorithm = 1;
        for (const auto point : sequence)
        {
            // An ordinary switch keeps continuous parameters live on its
            // outgoing voice until the duck bottom. Compare the same explicit
            // Depth on both sides of that window, including when leaving Chorus.
            const bool chorusAudible = point.algorithm == 2 || previousAlgorithm == 2;
            for (auto* p : { changed.get(), oldDefault.get() })
            {
                setPlain (*p, pid::algorithm, static_cast<float> (point.algorithm));
                setPlain (*p, pid::dimMode, static_cast<float> (point.dimMode));
                setPlain (*p, pid::chorusDepth, chorusAudible || p == oldDefault.get() ? .5f : newDepth);
            }
            bool identical = true;
            float maxDifference = 0.f;
            for (int block = 0; block < 64; ++block)
            {
                for (int i = 0; i < a.getNumSamples(); ++i, ++time)
                {
                    a.setSample (0, i, .2f * std::sin (.035f * static_cast<float> (time)));
                    a.setSample (1, i, .15f * std::sin (.091f * static_cast<float> (time)));
                }
                b.makeCopyOf (a, true);
                changed->processBlock (a, midi);
                oldDefault->processBlock (b, midi);
                for (int channel = 0; channel < 2; ++channel)
                    for (int i = 0; i < a.getNumSamples(); ++i)
                    {
                        const auto l = a.getSample (channel, i), r = b.getSample (channel, i);
                        identical = identical && juce::exactlyEqual (l, r);
                        maxDifference = std::max (maxDifference, std::abs (l - r));
                    }
            }
            const auto& adopted = changed->getEngine().getAdoptedParameters();
            const bool match = identical && static_cast<int> (adopted.algorithm) == point.algorithm
                && (point.algorithm != 3 || adopted.dimMode == point.dimMode + 1)
                && changed->getLatencySamples() == oldDefault->getLatencySamples();
            check (match, "Chorus Depth: unaffected voices, explicit Chorus and their switches match the 50% control");
            if (! match)
                std::printf ("  OS id %d algorithm %d Dimensional %d, adopted %d mode %d, max difference %.9g\n",
                             factorId, point.algorithm, point.dimMode, static_cast<int> (adopted.algorithm),
                             adopted.dimMode, (double) maxDifference);
            previousAlgorithm = point.algorithm;
        }
        changed->releaseResources();
        oldDefault->releaseResources();
    }
}

static void run()
{
    std::printf ("Chorus Depth: default, editor reset and compatibility\n");
    defaultsAndFactory();
    recovery();
    inactiveAlgorithms();
}
} // namespace chorus_depth_default_tests
