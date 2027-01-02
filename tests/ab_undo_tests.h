#include <bit>

// NR-022 / ADR-0008: a completed edit belongs to its outgoing A/B slot even
// when the editor's coalescer timer has not run. No message pumping or sleeps.
static void testAbSwitchPreservesACompletedUnpolledEdit()
{
    std::printf ("State test 149: completed user edits survive direct A/B switches before the poll\n");

    for (const bool toggle : { false, true })
        for (const bool polled : { false, true })
        {
            auto owner = std::make_unique<AnamorphAudioProcessor>();
            auto& p = *owner;
            auto* width = p.getAPVTS().getParameter (pid::width);
            check (width != nullptr, "149: width exists");
            if (width == nullptr) continue;
            const float initial = width->getValue();
            const auto edit = [&] (float value)
            {
                width->beginChangeGesture();
                width->setValueNotifyingHost (value);
                width->endChangeGesture();
            };
            const auto changeSlot = [&] (int slot)
            {
                if (toggle) p.abToggle();
                else        p.abSwitchTo (slot);
            };

            // Give B a distinct sound and an independent history before the
            // outgoing A edit. A false global/shared-stack fix cannot pass this.
            p.abSwitchTo (1);
            edit (0.81f);
            p.pollUndoCoalesce();
            check (p.canUndo() && ! p.canRedo(), "149 control: B owns one committed edit");
            p.abSwitchTo (0);
            checkNear (rawOf (p, pid::width), initial, 1.0e-6, "149 control: A starts independently");
            check (! p.canUndo() && ! p.canRedo(), "149 control: A owns no B history");

            const float values[] { 0.23f, 0.67f };
            for (int cycle = 0; cycle < 2; ++cycle)
            {
                edit (values[cycle]);
                // Host automation after the gesture is outside the user step.
                // Whole-state snapshots manufactured at the switch would undo it.
                const float drive = cycle == 0 ? 0.31f : 0.42f;
                setRaw (p, pid::drive, drive);
                if (cycle == 0)
                {
                    p.abSwitchTo (0); // selecting the same slot is an inert input
                    check (! p.canUndo(), "149 control: same-slot selection does not commit a pending edit");
                }
                if (polled) p.pollUndoCoalesce(); // positive control on original code
                changeSlot (1);
                checkNear (rawOf (p, pid::width), 0.81f, 1.0e-6, "149: switch adopts B sound");
                check (p.canUndo() && ! p.canRedo(), "149: B retains its independent history");
                p.undo();
                checkNear (rawOf (p, pid::width), initial, 1.0e-6, "149: B undo reaches its own before-value");
                check (! p.canUndo(), "149: switching did not add a B undo step");
                p.redo();
                checkNear (rawOf (p, pid::width), 0.81f, 1.0e-6, "149: B redo reaches its own after-value");
                changeSlot (0);
                checkNear (rawOf (p, pid::width), values[cycle], 1.0e-6, "149: A sound survives the detour");
                check (p.canUndo() && ! p.canRedo(), "149: A's completed edit survives an unpolled switch");
                p.undo();
                checkNear (rawOf (p, pid::width), cycle == 0 ? initial : values[0], 1.0e-6,
                           "149: A undo restores the completed gesture's before-value");
                checkNear (rawOf (p, pid::drive), drive, 1.0e-6,
                           "149: A undo preserves a later host write outside the gesture");
                if (cycle == 0) check (! p.canUndo(), "149: A/B switching itself is not undoable");
                p.redo();
                checkNear (rawOf (p, pid::width), values[cycle], 1.0e-6,
                           "149: A redo restores the completed gesture's after-value");
                check (! p.canRedo(), "149: a completed gesture creates exactly one redo entry");
            }
            p.undo(); p.undo();
            checkNear (rawOf (p, pid::width), initial, 1.0e-6, "149: repeated cycles retain both A edits");
            check (! p.canUndo(), "149: exactly the two A edits are in A's history");
        }

    // Neither a bare host write nor an empty gesture is an undoable user edit.
    // Always pushing a step, or pushing the A/B switch itself, fails these controls.
    for (const bool emptyGesture : { false, true })
    {
        auto p = std::make_unique<AnamorphAudioProcessor>();
        setRaw (*p, pid::width, 0.77f);
        if (emptyGesture)
            if (auto* width = p->getAPVTS().getParameter (pid::width))
            {
                width->beginChangeGesture();
                width->endChangeGesture();
            }
        p->abSwitchTo (1);
        check (! p->canUndo() && ! p->canRedo(), "149 control: an untouched B has no switch history");
        p->abSwitchTo (0);
        checkNear (rawOf (*p, pid::width), 0.77f, 1.0e-6, "149 control: an automated sound still survives A/B");
        check (! p->canUndo() && ! p->canRedo(), "149 control: automation/empty gestures create no undo entry");
    }
}

// ADR-0008: an identical A/B Copy must leave both ends of the target
// history intact. A change in just one restorable field still counts.
static void testIdenticalAbCopy()
{
    std::printf ("State test 149: Copy changes history only for a different destination\n");
    using Presets = anamorph::PresetManager;
    using Selection = Presets::Selection;
    const auto bits = [] (float v) { return std::bit_cast<std::uint32_t> (v); };
    for (int source : { 0, 1 })
    {
        auto owner = std::make_unique<AnamorphAudioProcessor>();
        auto& p = *owner;
        const int target = 1 - source;
        p.abSwitchTo (source);
        const auto initial = rawOf (p, pid::width);
        setRaw (p, pid::bypass, 1.0f);
        p.abCopyToOther();
        p.abSwitchTo (target);
        check (bits (rawOf (p, pid::bypass)) == bits (1.0f) && ! p.canUndo() && ! p.canRedo(),
               "149 Copy: shared Bypass alone cannot create a target step");
        p.abSwitchTo (source);

        auto* width = p.getAPVTS().getParameter (pid::width);
        check (width != nullptr, "149 Copy: Width exists");
        if (width == nullptr) continue;
        width->beginChangeGesture();
        width->setValueNotifyingHost (0.25f);
        width->endChangeGesture();
        const auto edited = width->getValue();
        check (bits (edited) != bits (initial), "149 Copy: source gesture changed Width");
        p.abCopyToOther(); // before the source timer poll
        for (int i = 0; i < 130; ++i)
            p.abCopyToOther();
        p.abSwitchTo (target);
        check (p.canUndo() && bits (rawOf (p, pid::width)) == bits (edited), "149 Copy: changed sound and one real step");
        p.undo();
        check (bits (rawOf (p, pid::width)) == bits (initial) && ! p.canUndo() && p.canRedo(),
               "149 Copy: duplicates cannot evict or bury the actual change");
        p.abSwitchTo (source);
        check (p.canUndo() && ! p.canRedo(), "149 Copy: unpolled source gesture survives Copy");
        p.undo();
        check (! p.canUndo() && p.canRedo() && bits (rawOf (p, pid::width)) == bits (initial),
               "149 Copy: source independently back at the target sound");
        p.abCopyToOther();
        check (! p.canUndo() && p.canRedo(), "149 Copy: no-op preserves source Redo");
        p.abSwitchTo (target);
        check (! p.canUndo() && p.canRedo(), "149 Copy: no-op preserves target Redo");
        p.redo();
        check (bits (rawOf (p, pid::width)) == bits (edited) && ! p.canRedo(), "149 Copy: original Redo is still usable");
        p.undo();
        p.abSwitchTo (source);
        setRaw (p, pid::width, 0.75f);
        const auto different = rawOf (p, pid::width);
        p.abCopyToOther();
        p.abSwitchTo (target);
        check (bits (different) != bits (initial) && bits (different) != bits (edited)
                   && bits (rawOf (p, pid::width)) == bits (different) && p.canUndo() && ! p.canRedo(),
               "149 Copy: a different Copy replaces target Redo");
        p.undo();
        check (bits (rawOf (p, pid::width)) == bits (initial) && ! p.canUndo(), "149 Copy: changed Copy still undoes once");
    }

    // Copy onto a point with valid history on BOTH sides. Undo/Redo
    // on the destination must still walk the original user gestures.
    {
        auto owner = std::make_unique<AnamorphAudioProcessor>();
        auto& p = *owner;
        p.abSwitchTo (1);
        auto* width = p.getAPVTS().getParameter (pid::width);
        check (width != nullptr, "149 Copy: target Width exists");
        if (width != nullptr)
        {
            const auto original = bits (width->getValue());
            const auto edit = [&] (float position)
            {
                width->beginChangeGesture();
                width->setValueNotifyingHost (position);
                width->endChangeGesture();
                p.pollUndoCoalesce();
                return width->getValue();
            };
            const auto first = edit (0.25f);
            const auto second = edit (0.75f);
            p.undo();
            check (bits (width->getValue()) == bits (first) && p.canUndo() && p.canRedo(),
                   "149 Copy: destination is between two different user steps");
            p.abSwitchTo (0);
            setRaw (p, pid::width, first);
            p.abCopyToOther();
            p.abSwitchTo (1);
            check (p.canUndo() && p.canRedo(), "149 Copy: no-op preserves both stacks");
            p.undo();
            check (bits (width->getValue()) == original && ! p.canUndo(), "149 Copy: one Undo reaches the start");
            p.redo();
            p.redo();
            check (bits (width->getValue()) == bits (second) && ! p.canRedo(), "149 Copy: both Redos still apply");
        }
    }

    // Each can change while the visible dirty signature stays identical.
    for (const char* id : { pid::algorithm, pid::advancedMode, pid::mbSolo })
    {
        auto owner = std::make_unique<AnamorphAudioProcessor>();
        auto& p = *owner;
        const auto before = rawOf (p, id);
        const auto sig = Presets::soundSignatureFor (p.getAPVTS());
        setRaw (p, id, std::strcmp (id, pid::algorithm) == 0 ? std::nextafter (before, 1.0f) : 1.0f - before);
        const auto after = rawOf (p, id);
        check (bits (before) != bits (after) && sig == Presets::soundSignatureFor (p.getAPVTS()),
               "149 Copy: exact raw or non-preset parameter changed under the same signature");
        p.abCopyToOther();
        p.abCopyToOther();
        p.abSwitchTo (1);
        check (bits (rawOf (p, id)) == bits (after) && p.canUndo(), "149 Copy: exact slot-only change recorded");
        p.undo();
        check (bits (rawOf (p, id)) == bits (before) && ! p.canUndo(), "149 Copy: exact raw value restored once");
        p.redo();
        check (bits (rawOf (p, id)) == bits (after) && ! p.canRedo(), "149 Copy: exact raw value reapplied once");
    }

    // Only metadata moves. No disk reads or storage assumptions in this case.
    const auto folder = Presets::presetDirectory();
    const Selection factory { Selection::Kind::factory, "one", {} };
    const Selection user { Selection::Kind::userFile, {}, folder.getChildFile ("Pulse.anamorph") };
    const auto metaChange = [] (Selection oldRow, Selection newRow,
                                juce::String newName, juce::String newBase)
    {
        auto owner = std::make_unique<AnamorphAudioProcessor>();
        auto& p = *owner;
        auto& m = p.getPresets();
        p.abSwitchTo (1);
        m.setMeta ("Pulse", "first", oldRow);
        p.abSwitchTo (0);
        m.setMeta (newName, newBase, newRow);
        p.abCopyToOther();
        p.abCopyToOther();
        p.abSwitchTo (1);
        const auto at = [&] (const Selection& row, const juce::String& name, const juce::String& base)
        {
            return m.currentName() == name && m.baseline() == base && m.selection() == row
                && m.selection().file.getFullPathName() == row.file.getFullPathName();
        };
        check (at (newRow, newName, newBase) && p.canUndo(), "149 Copy: metadata alone is a change");
        p.undo();
        check (at (oldRow, "Pulse", "first") && ! p.canUndo(), "149 Copy: exact old reference after one Undo");
        p.redo();
        check (at (newRow, newName, newBase) && ! p.canRedo(), "149 Copy: exact new reference after one Redo");
    };
    metaChange (factory, factory, "Other", "first");
    metaChange (user, user, "Pulse", "second");
    metaChange ({}, factory, "Pulse", "first");
    metaChange (factory, { Selection::Kind::factory, "two", {} }, "Pulse", "first");
    metaChange (factory, user, "Pulse", "first");
    metaChange (user, { Selection::Kind::userFile, {}, folder.getChildFile ("pulse.anamorph") }, "Pulse", "first");

    // The decoded slot can be a text tree, a legacy tree or unusable.
    // Compare the value that would actually be asserted (ADR-0037).
    enum class Slot { current, legacy, invalidRaw, missing };
    for (auto variant : { Slot::current, Slot::legacy, Slot::invalidRaw, Slot::missing })
    {
        auto owner = std::make_unique<AnamorphAudioProcessor>();
        auto& p = *owner;
        auto root = stateTreeOf (p);
        auto ab = root.getChildWithName ("AB");
        auto b = juce::ValueTree::fromXml (ab["slotBParams"].toString());
        auto node = b.getChildWithProperty ("id", pid::width);
        check (node.isValid(), "149 Copy: session has an inactive Width");
        if (! node.isValid()) continue;
        if (variant == Slot::legacy) node.removeProperty ("raw", nullptr);
        if (variant == Slot::invalidRaw) node.setProperty ("raw", "invalid", nullptr);
        ab.setProperty ("slotBParams", variant == Slot::missing ? juce::String ("<Wrong/>") : b.toXmlString(), nullptr);
        const auto blob = BlobCodec::wrap (*root.createXml());
        p.setStateInformation (blob.getData(), (int) blob.getSize());
        p.abCopyToOther();
        p.abSwitchTo (1);
        check (bits (rawOf (p, pid::width)) == bits (0.5f) && ! p.canUndo() && ! p.canRedo(),
               "149 Copy: restored, repaired or re-seeded equivalent slot creates no step");
    }
}
