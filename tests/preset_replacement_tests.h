#pragma once

#include "preset_choice_fixture.h"
#include "PresetStorage.h"
#include <thread>

namespace presetReplacementTests
{
using Manager = anamorph::PresetManager;
using Result = Manager::SaveResult;
using Editor = AnamorphAudioProcessorEditor;
using Processor = AnamorphAudioProcessor;
namespace storage = anamorph::presetStorage;

static juce::MemoryBlock read (const juce::File& file)
{
    juce::MemoryBlock bytes;
    check (file.loadFileAsData (bytes), "read the whole replacement fixture");
    return bytes;
}

template <class T, class Predicate>
static T* find (juce::Component& root, Predicate matches)
{
    if (auto* result = dynamic_cast<T*> (&root); result != nullptr && matches (*result)) return result;
    for (auto* child : root.getChildren())
        if (auto* found = find<T> (*child, matches)) return found;
    return nullptr;
}

static void checkSaveAnimations (Editor& editor, juce::Button& save, const presetChoice::Buttons& choice)
{
    auto* toggle = find<juce::ToggleButton> (editor, [] (auto& b) { return b.getButtonText() == "UI Animations"; });
    auto* cancel = find<juce::Button> (*save.getParentComponent(), [&] (auto& b) {
        return b.getParentComponent() == save.getParentComponent() && b.getButtonText() == "Cancel";
    });
    check (toggle && toggle->onClick && cancel, "found the actual Settings switch and Save pair");
    if (! toggle || ! toggle->onClick || ! cancel) return;

    const auto initial = toggle->getToggleState();
    const auto setAnimations = [&] (bool on) {
        toggle->setToggleState (on, juce::dontSendNotification);
        toggle->onClick();
    };
    // No peer: all four hover targets are off. Start mid-fade to exercise
    // the real per-frame driver without requiring a display or a cursor.
    const std::array<juce::Button*, 4> buttons { &save, cancel, choice.replace, choice.cancel };
    for (auto* b : buttons)
    {
        check (b->getProperties().contains ("hovA") && b->getProperties().contains ("actA"),
               "Save action registered with the shared animation driver");
        b->getProperties().set ("hovA", 0.5);
    }
    setAnimations (true);
    editor.stepMicroAnims (0.016);
    const auto value = [] (juce::Button* b) { return (double) b->getProperties()["hovA"]; };
    const auto expected = value (&save);
    check (expected > 0.0 && expected < 0.5 && std::all_of (buttons.begin(), buttons.end(), [&] (auto* b) {
        return juce::exactlyEqual (value (b), expected);
    }), "all four Save actions take the same intermediate hover step");
    setAnimations (false);
    editor.stepMicroAnims (0.016);
    check (std::all_of (buttons.begin(), buttons.end(), [&] (auto* b) {
        return juce::exactlyEqual (value (b), 0.0);
    }), "disabling UI Animations lands all four buttons immediately");
    setAnimations (initial);
}

static void storageControls (const juce::File& folder)
{
    // Test the commit primitives after the final existence check. Omitting
    // no-replace here must fail even with the higher-level check intact.
    storage::Directory dir;
    const bool opened = dir.open (folder);
    check (opened, "local test volume supplies directory identity");
    if (! opened) return;
    const auto target = folder.getChildFile ("collision.anamorph");
    const juce::MemoryBlock incoming ("edited", 6);
    storage::Stage stage { dir, ".create-control.tmp", {} };
    check (stage.write (incoming), "prepared new file verified before late arrival");
    check (target.replaceWithText ("winner"), "a competing writer landed before commit");
    check (! stage.commit (target.getFileName(), false) && target.loadFileAsString() == "winner",
           "late arrival survives even after the last absence check");
    const auto moved = folder.getChildFile (".swapped-control.tmp");
    {
        storage::Stage mine { dir, moved.getFileName(), {} };
        check (mine.write (incoming) && moved.moveFileTo (folder.getChildFile (".original-control.tmp"))
               && moved.replaceWithText ("foreign"), "a different stage took the observed name");
        check (! mine.commit ("Swapped.anamorph", false), "a substituted stage cannot be published");
    }
    check (moved.loadFileAsString() == "foreign", "cleanup cannot delete a substituted stage");
    moved.deleteFile();
    folder.getChildFile (".original-control.tmp").deleteFile();
   #if ! JUCE_WINDOWS
    const auto real = folder.getChildFile ("actual");
    const auto redirected = folder.getChildFile ("RollyTech");
    storage::Directory redirectedDir;
    check (real.createDirectory().wasOk()
           && ::symlink (real.getFullPathName().toRawUTF8(), redirected.getFullPathName().toRawUTF8()) == 0,
           "fixture substituted an application ancestor");
    check (! redirectedDir.prepare (redirected.getChildFile ("Anamorph/Presets"), 2)
           && ! real.getChildFile ("Anamorph").exists(), "refuse before creating children below a link");
    redirected.deleteFile();
    real.deleteFile();
   #endif
    storage::Revision old;
    old.inspect (dir, target.getFileName(), Manager::maxPresetBytes);
    check (old.kind == storage::Kind::present, "pinned a revision for two cooperating writers");
    if (old.kind == storage::Kind::present)
    {
        storage::Stage winner { dir, old.id.stage(), {} };
        check (winner.write (incoming), "first writer claimed the verified sibling");
        {
            storage::Stage other { dir, old.id.stage(), {} };
            check (! other.write (juce::MemoryBlock ("other", 5)), "contender refused without retrying");
        }
        check (read (folder.getChildFile (old.id.stage())) == incoming,
               "refusal never reclaimed the successful writer's stage");
        check (old.matches (dir, target.getFileName(), Manager::maxPresetBytes)
               && winner.commit (target.getFileName(), true) && read (target) == incoming,
               "only the holder can publish the observed replacement");
        storage::Stage delayed { dir, old.id.stage(), {} };
        check (delayed.write (incoming) && ! old.matches (dir, target.getFileName(), Manager::maxPresetBytes),
               "successful later claim does not confer permission for the next revision");
    }
    target.deleteFile();
}

// The label "Default" is deliberately insufficient: the rows have
// different origins. Exercise the real dialog while the timer can run.
static void checkSaveTiming()
{
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("save-timing");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    const juce::String name ("Default");
    const auto file = dir.getChildFile (name + Manager::fileSuffix());
    enum class Poll { beforeSave, duringQuestion, atCommit };
    for (auto when : { Poll::beforeSave, Poll::duringQuestion, Poll::atCommit })
    {
        auto seed = std::make_unique<Processor>();
        seed->getAPVTS().getParameter (pid::width)->setValueNotifyingHost (0.75f);
        check (seed->getPresets().saveUser (name) == Manager::OpResult::completed,
               "timing: seed a different User Default");
        const auto original = read (file);
        seed.reset();

        auto p = std::make_unique<Processor>();
        p->prepareToPlay (48000.0, 128);
        auto& pm = p->getPresets();
        const auto factory = pm.selection();
        const auto first = pm.baseline();
        const auto factoryIndex = pm.currentIndex();
        check (factory.kind == Manager::Selection::Kind::factory && factoryIndex >= 0
               && pm.currentName() == name && ! pm.isDirty(), "timing: start on Factory Default");
        std::unique_ptr<juce::AudioProcessorEditor> window (p->createEditor());
        auto& editor = dynamic_cast<Editor&> (*window);
        auto* save = find<juce::Button> (editor, [] (auto& b) { return b.getButtonText() == "Save"; });
        auto* label = find<juce::Button> (editor, [] (auto& b) { return b.getComponentID() == "presetname"; });
        auto* undo = find<juce::Button> (editor, [] (auto& b) { return b.getTooltip() == "Undo"; });
        auto* redo = find<juce::Button> (editor, [] (auto& b) { return b.getTooltip() == "Redo"; });
        check (save && label && undo && redo, "timing: actual editor buttons and caption");
        if (! save || ! label || ! undo || ! redo) return;
        auto* width = p->getAPVTS().getParameter (pid::width);
        const auto before = width->getValue();
        width->beginChangeGesture();
        width->setValueNotifyingHost (0.25f);
        width->endChangeGesture();
        const auto after = width->getValue();
        if (when == Poll::beforeSave) p->pollUndoCoalesceFromTimer();
        check (! juce::exactlyEqual (before, after) && p->canUndo() == (when == Poll::beforeSave),
               "timing: gesture and the first poll are distinguishable");
        editor.showSavePreset (true);
        save->onClick(); // unchanged, prefilled name
        auto* replace = find<juce::Button> (editor, [] (auto& b) { return b.getButtonText() == "Replace"; });
        check (replace != nullptr && pm.selection() == factory && read (file) == original,
               "timing: merely opening the question has no save effect");
        if (replace == nullptr) return;
        if (when == Poll::duringQuestion) p->pollUndoCoalesceFromTimer();
        check (p->canUndo() == (when != Poll::atCommit), "timing: pending and collected histories differ before Replace");
        replace->onClick();
        const auto saved = read (file);
        const auto userIndex = pm.currentIndex();
        const auto reference = pm.baseline();
        const auto atUser = [&]
        {
            return pm.selection().kind == Manager::Selection::Kind::userFile && pm.selection().file == file
                && pm.currentIndex() == userIndex && pm.baseline() == reference && ! pm.isDirty()
                && pm.currentName() == name && label->getButtonText() == name && label->getTitle() == name
                && juce::exactlyEqual (width->getValue(), after);
        };
        check (userIndex >= 0 && userIndex != factoryIndex && saved != original && atUser(),
               "timing: confirmed replacement selects clean User Default");
        for (int cycle = 0; cycle < 2; ++cycle)
        {
            undo->onClick();
            check (pm.selection() == factory && pm.currentIndex() == factoryIndex && pm.baseline() == first
                   && ! pm.isDirty() && label->getButtonText() == name && label->getTitle() == name
                   && juce::exactlyEqual (width->getValue(), before) && ! p->canUndo() && p->canRedo(),
                   "timing: Undo returns to the clean Factory row and original parameters");
            redo->onClick();
            check (atUser() && p->canUndo() && ! p->canRedo(),
                   "timing: Redo returns to clean User Default, independent of timer order");
        }
        check (read (file) == saved, "timing: history never restored old file bytes");
        juce::MemoryBlock session;
        p->getStateInformation (session);
        auto reopened = std::make_unique<Processor>();
        reopened->setStateInformation (session.getData(), (int) session.getSize());
        auto& m = reopened->getPresets();
        check (m.selection().file == file && m.currentIndex() == userIndex && ! m.isDirty()
               && ! reopened->canUndo() && ! reopened->canRedo(),
               "timing: session after Redo retains the correct row without retaining history");
        p->editorBeingDeleted (window.get());
        window.reset();
        p->releaseResources();
    }
}

static void editWidth (Processor& p, float position)
{
    auto* param = p.getAPVTS().getParameter (pid::width);
    param->beginChangeGesture();
    param->setValueNotifyingHost (position);
    param->endChangeGesture();
    p.pollUndoCoalesce();
}

static void checkSavedPosition()
{
    using Op = Manager::OpResult;
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("save-position");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    auto p = std::make_unique<Processor>();
    auto& pm = p->getPresets();
    auto* width = p->getAPVTS().getParameter (pid::width);
    const auto factory = pm.selection();
    const auto original = width->getValue();
    const auto at = [&] (float w, const Manager::Selection& row, bool dirty)
    {
        return pm.selection() == row && juce::exactlyEqual (width->getValue(), w) && pm.isDirty() == dirty;
    };

    editWidth (*p, 0.25f);
    const auto first = width->getValue();
    check (pm.saveUser ("First") == Op::completed, "position: save an already collected edit to a new file");
    const auto firstFile = pm.selection();
    const auto firstBytes = read (firstFile.file);
    editWidth (*p, 0.75f);
    const auto last = width->getValue();
    p->undo();
    check (at (first, firstFile, false) && p->canUndo() && p->canRedo(),
           "position: Undo of a later edit reaches the clean saved point");
    p->undo();
    check (at (original, factory, false) && ! p->canUndo(), "position: no step for Save");
    p->redo();
    check (at (first, firstFile, false) && pm.currentName() == "First",
           "position: Redo of the first edit must reach the same point");
    check (pm.saveUser ("Second") == Op::completed && p->canUndo() && p->canRedo(),
           "position: Save As between steps preserves both stacks");
    const auto secondFile = pm.selection();
    const auto secondBytes = read (secondFile.file);
    check (pm.saveUser ("Second") == Op::completed && p->canRedo(),
           "position: saving the same sound again cannot discard Redo");
    p->redo();
    check (at (last, firstFile, true) && ! p->canRedo(), "position: next position retains its own identity");
    p->undo();
    check (at (first, secondFile, false) && pm.currentName() == "Second",
           "position: Undo from above returns to Save As");
    p->undo();
    check (at (original, factory, false) && ! p->canUndo(), "position: earlier Factory point untouched");
    check (pm.saveUser ("Zero") == Op::completed && ! p->canUndo() && p->canRedo(),
           "position: save at the bottom with only Redo available");
    const auto zero = pm.selection();
    p->redo();
    check (at (first, secondFile, false) && pm.currentName() == "Second",
           "position: Redo from below returns to Save As");
    p->undo();
    check (at (original, zero, false) && ! p->canUndo(), "position: bottom position now names the saved file");
    check (read (firstFile.file) == firstBytes && read (secondFile.file) == secondBytes,
           "position: neither side of the history cursor rewrites a file");

    // A whole step keeps its original snapshot even if automation changes
    // the same parameter between the load and Save As.
    check (pm.loadFile (firstFile.file) == Op::completed && p->canUndo() && ! p->canRedo(),
           "position: real preset load created a whole step and cleared old Redo");
    width->setValueNotifyingHost (0.75f);
    check (pm.saveUser ("Whole") == Op::completed && ! pm.isDirty(), "position: save automated whole step");
    const auto whole = pm.selection();
    p->undo();
    check (at (original, zero, false), "position: prior whole snapshot still present");
    p->redo();
    check (at (first, whole, true), "position: whole Redo retains its sound, dirty against the actual saved reference");

    // Start a new slot history with a whole Copy. A temporary decision
    // cannot be attached to the outgoing slot or to a pending command.
    p->abCopyToOther();
    p->abSwitchTo (1);
    check (p->canUndo() && at (first, whole, true), "position: B owns a real Copy");
    {
        Processor::ScopedUserTransaction tx (*p);
        check (pm.saveUser ("Copied") == Op::deferred && pm.selection() == whole,
               "position: a deferred Save does not yet relabel B");
    }
    const auto copied = pm.selection();
    check (pm.currentName() == "Copied" && at (first, copied, false), "position: B labelled at actual completion");
    p->undo();
    check (at (original, factory, false) && ! p->canUndo(), "position: Copy Undo still uses B's own previous state");
    p->redo();
    check (at (first, copied, false), "position: Copy Redo uses the saved B identity");
    p->abSwitchTo (0);
    check (at (first, whole, true), "position: local Save As in B leaves A alone");
}

static void checkLocalSaveReference()
{
    using Op = Manager::OpResult;
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("local-reference");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    auto a = std::make_unique<Processor>();
    auto& owner = a->getPresets();
    check (owner.saveUser ("Pulse") == Op::completed, "instances: seed a shared file");
    const auto file = owner.selection().file;
    auto b = std::make_unique<Processor>();
    auto& other = b->getPresets();
    check (other.loadFile (file) == Op::completed, "instances: second processor loaded that revision");
    const auto reference = other.baseline();
    auto* width = b->getAPVTS().getParameter (pid::width);
    const auto initial = width->getValue();
    const auto question = Manager::inspectSave ("Pulse");
    editWidth (*a, 0.25f);
    check (owner.saveUser ("Pulse") == Op::completed && ! owner.isDirty() && reference != owner.baseline(),
           "instances: first processor overwrote the same file");
    const auto bytes = read (file);
    other.refresh();
    Result response = Result::saved;
    check (other.saveUser (question, [&] (auto result) { response = result; }) == Op::failed
           && response == Result::changed && read (file) == bytes, "instances: old approval cannot overwrite a newer revision");
    check (juce::exactlyEqual (width->getValue(), initial) && other.baseline() == reference && ! other.isDirty(),
           "instances: refresh and stale refusal leave the second processor clean at its original revision");
    juce::MemoryBlock session;
    b->getStateInformation (session);
    auto reopened = std::make_unique<Processor>();
    reopened->setStateInformation (session.getData(), (int) session.getSize());
    check (reopened->getPresets().baseline() == reference && ! reopened->getPresets().isDirty()
           && reopened->getPresets().selection().file == file, "instances: project reopen preserves that local reference");
    editWidth (*b, 0.25f);
    check (other.isDirty() && ! owner.isDirty(), "instances: matching the newer disk sound is still a local edit");
    b->undo();
    check (! other.isDirty() && other.baseline() == reference, "instances: Undo compares with B's known sound");
    check (other.loadFile (file) == Op::completed && ! other.isDirty() && other.baseline() == owner.baseline()
           && ! b->canRedo(), "instances: only explicit reload adopts the newer file");
    b->undo();
    check (! other.isDirty() && other.baseline() == reference && juce::exactlyEqual (initial, width->getValue()),
           "instances: Undo of explicit reload restores the local historical revision");
}

// A write changes the reference sound, not the gesture endpoints. Exercise the
// actual caption as well as the metadata, including a Save before the next poll.
static void checkReplacementHistory (bool polled)
{
    using Op = Manager::OpResult;
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile (polled ? "history" : "immediate");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    auto owner = std::make_unique<Processor>();
    owner->prepareToPlay (48000.0, 128);
    auto& pm = owner->getPresets();
    const juce::String name ("Pulse");
    const auto file = dir.getChildFile (name + Manager::fileSuffix());
    auto* width = owner->getAPVTS().getParameter (pid::width);
    const auto bits = [&] { return std::bit_cast<std::uint32_t> (width->getValue()); };
    const auto before = bits();
    check (pm.saveUser (name) == Op::completed, "history: seeded the user file");
    const auto original = read (file);
    const auto oldBaseline = pm.baseline();

    std::unique_ptr<juce::AudioProcessorEditor> window (owner->createEditor());
    auto& editor = dynamic_cast<Editor&> (*window);
    auto* save = find<juce::Button> (editor, [] (auto& b) { return b.getButtonText() == "Save"; });
    auto* label = find<juce::Button> (editor, [] (auto& b) { return b.getComponentID() == "presetname"; });
    auto* undo = find<juce::Button> (editor, [] (auto& b) { return b.getTooltip() == "Undo"; });
    auto* redo = find<juce::Button> (editor, [] (auto& b) { return b.getTooltip() == "Redo"; });
    check (save && label && undo && redo, "history: found the four real controls");
    if (! save || ! label || ! undo || ! redo) return;

    width->beginChangeGesture();
    width->setValueNotifyingHost (0.25f);
    width->endChangeGesture();
    const auto after = bits();
    if (polled) owner->pollUndoCoalesce();
    check (before != after && pm.isDirty() && owner->canUndo() == polled, "history: edit and poll premise");
    editor.showSavePreset (true);
    save->onClick();
    auto* replace = find<juce::Button> (editor, [] (auto& b) { return b.getButtonText() == "Replace"; });
    check (replace != nullptr, "history: same name opened the actual replacement prompt");
    if (replace == nullptr) return;
    replace->onClick();
    const auto saved = read (file);
    const auto baseline = pm.baseline();
    auto peer = std::make_unique<Processor>();
    check (saved != original && baseline != oldBaseline && pm.selection().file == file
           && peer->getPresets().loadFile (file) == Op::completed
           && std::bit_cast<std::uint32_t> (peer->getAPVTS().getParameter (pid::width)->getValue()) == after,
           "history: independent file load restores the new Width");
    const auto matches = [&] (std::uint32_t expected, bool dirty) {
        const auto text = name + (dirty ? " *" : "");
        return bits() == expected && pm.isDirty() == dirty && pm.baseline() == baseline
            && pm.selection().file == file && label->getButtonText() == text && label->getTitle() == text;
    };
    check (matches (after, false) && owner->canUndo(), "history: saved sound has no star and retains the edit");
    for (int cycle = 0; cycle < 2; ++cycle)
    {
        undo->onClick();
        check (matches (before, true) && owner->canRedo() && ! owner->canUndo() && read (file) == saved,
               "history: Undo shows the star against the replacement and never rewrites the file");
        redo->onClick();
        check (matches (after, false) && owner->canUndo() && ! owner->canRedo() && read (file) == saved,
               "history: Redo clears both stars against the replacement without a second Save");
    }

    // A rejected revision and an unreadable file cannot become a new baseline.
    const auto stale = Manager::inspectSave (name);
    const juce::String broken ("<!DOCTYPE invalid><ANAMORPH/>");
    check (file.replaceWithText (broken) && pm.saveUser (stale, {}) == Op::failed
           && pm.loadFile (file) == Op::failed && matches (after, false),
           "history: stale Save and malformed Load preserve the last successful baseline");
    undo->onClick();
    check (matches (before, true) && file.loadFileAsString() == broken, "history: Undo ignores damaged disk content");
    check (file.deleteFile(), "history: removed the damaged file");
    redo->onClick();
    check (matches (after, false) && ! file.exists(), "history: Redo uses memory and never recreates a missing file");

    // Redo moves Width only. An unrelated host value must still keep the star on.
    undo->onClick();
    auto* gain = owner->getAPVTS().getParameter (pid::outputGain);
    const auto savedGain = gain->getValue();
    gain->setValueNotifyingHost (0.75f);
    const auto hostGain = gain->getValue();
    owner->pollUndoCoalesce();
    redo->onClick();
    check (! juce::exactlyEqual (savedGain, hostGain) && juce::exactlyEqual (gain->getValue(), hostGain)
           && matches (after, true), "history: Redo preserves unrelated automation and its star");
    gain->setValueNotifyingHost (savedGain);
    owner->pollUndoCoalesce();
    check (! pm.isDirty(), "history: matching all saved values clears the marker");

    owner->editorBeingDeleted (window.get());
    window.reset();
    owner->releaseResources();
}

static void checkSavedSlots()
{
    using Op = Manager::OpResult;
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("saved-slots");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    auto p = std::make_unique<Processor>();
    p->prepareToPlay (48000.0, 128);
    auto& pm = p->getPresets();
    const auto name = pm.currentName();
    const auto factory = pm.selection();
    const auto first = pm.baseline();
    check (factory.kind == Manager::Selection::Kind::factory && pm.saveUser (name) == Op::completed,
           "slots: user row deliberately shares the factory name");
    const auto user = pm.selection();
    auto* width = p->getAPVTS().getParameter (pid::width);
    const auto edit = [&] (float value) {
        width->beginChangeGesture();
        width->setValueNotifyingHost (value);
        width->endChangeGesture();
        p->pollUndoCoalesce();
    };
    p->abCopyToOther();
    edit (0.25f);
    check (pm.saveUser (name) == Op::completed && ! pm.isDirty(), "slots: overwrite A while B retains the first sound");
    const auto second = pm.baseline();
    juce::MemoryBlock session;
    std::thread host ([&] { p->getStateInformation (session); });
    host.join();
    auto reopened = std::make_unique<Processor>();
    reopened->setStateInformation (session.getData(), (int) session.getSize());
    reopened->abSwitchTo (1);
    check (reopened->getPresets().isDirty() && reopened->getPresets().baseline() == second,
           "slots: a host save already sees B compared with the newly written sound");
    p->abSwitchTo (1);
    check (pm.selection() == user && pm.isDirty() && pm.baseline() == second, "slots: B retains its sound and gains a star");
    p->undo();
    check (pm.selection() == factory && ! pm.isDirty() && pm.baseline() == first, "slots: same-name factory row stays clean");
    p->redo();
    check (pm.selection() == user && pm.isDirty() && pm.baseline() == second, "slots: Copy Redo restores the older sound, dirty");
    check (pm.loadFile (user.file) == Op::completed && ! pm.isDirty(), "slots: load the new sound in B");
    p->undo();
    check (pm.isDirty() && p->canRedo(), "slots: leave the whole preset load on B's Redo stack");
    p->abSwitchTo (0);
    edit (0.75f);
    {
        Processor::ScopedUserTransaction tx (*p);
        check (pm.saveUser (name) == Op::deferred && pm.baseline() == second && pm.isDirty(),
               "slots: no rebase when only queued");
    }
    const auto third = pm.baseline();
    check (third != second && ! pm.isDirty(), "slots: deferred write committed the next baseline");
    p->abSwitchTo (1);
    p->redo();
    check (juce::exactlyEqual (width->getValue(), 0.25f) && pm.isDirty() && pm.baseline() == third,
           "slots: B's whole Redo keeps its old endpoint but knows the latest save");
    p->undo();
    check (pm.isDirty() && pm.baseline() == third, "slots: whole Undo also uses the latest baseline");

    const auto external = dir.getSiblingFile (user.file.getFileName());
    check (user.file.copyFileTo (external) && pm.loadFile (external) == Op::completed,
           "slots: distinct file with identical label and bytes");
    const auto externalBase = pm.baseline();
    edit (0.25f);
    check (pm.saveUser (name) == Op::completed && pm.selection() == user, "slots: saved to the catalog, not the external file");
    p->undo();
    check (pm.currentName() == name && pm.selection().file == external && pm.baseline() == externalBase && ! pm.isDirty(),
           "slots: unrelated same-name user file keeps its own reference sound");
    p->releaseResources();
}

static void checkSavedCommandBoundaries()
{
    using Op = Manager::OpResult;
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("save-edges");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);

    // A real gesture endpoint may differ from the bytes subsequently saved.
    for (bool polled : { false, true })
    {
        auto p = std::make_unique<Processor>();
        auto& pm = p->getPresets();
        const auto factory = pm.selection();
        auto* width = p->getAPVTS().getParameter (pid::width);
        const auto before = width->getValue();
        width->beginChangeGesture();
        width->setValueNotifyingHost (0.25f);
        width->endChangeGesture();
        const auto manual = width->getValue();
        if (polled) p->pollUndoCoalesce();
        width->setValueNotifyingHost (0.375f);
        const auto automated = width->getValue();
        check (p->canUndo() == polled && ! juce::exactlyEqual (automated, manual)
               && pm.saveUser ("Automation") == Op::completed && ! pm.isDirty(),
               "edges: host moved the edited parameter before Save");
        const auto user = pm.selection();
        const auto reference = pm.baseline();
        p->undo();
        check (pm.selection() == factory && ! pm.isDirty() && juce::exactlyEqual (width->getValue(), before),
               "edges: pre-edit Factory endpoint preserved");
        p->redo();
        check (pm.selection() == user && pm.baseline() == reference && pm.isDirty()
               && juce::exactlyEqual (width->getValue(), manual),
               "edges: manual endpoint is dirty against the automated file");
        width->setValueNotifyingHost (automated);
        check (! pm.isDirty(), "edges: automation can still bring the sound back to clean");
    }

    auto p = std::make_unique<Processor>();
    auto& pm = p->getPresets();
    const auto factory = pm.selection();
    auto* width = p->getAPVTS().getParameter (pid::width);
    const auto initial = width->getValue();
    const auto scroll = [&] (float position)
    {
        Processor::ScopedWheelStep key (*p, Processor::wheelStepKeyFor (width));
        editWidth (*p, position);
    };
    scroll (0.25f);
    scroll (0.75f);
    const auto middle = width->getValue();
    check (pm.saveUser ("Scroll") == Op::completed, "edges: save a coalesced scroll");
    const auto user = pm.selection();
    const auto bytes = read (user.file);
    scroll (0.125f);
    p->undo();
    check (pm.selection() == user && ! pm.isDirty() && juce::exactlyEqual (width->getValue(), middle)
           && p->canUndo() && p->canRedo(), "edges: Save ends the old scroll chain");
    const auto stale = Manager::inspectSave ("Scroll");
    check (user.file.replaceWithText ("invalid") && pm.saveUser (stale, {}) == Op::failed
           && pm.loadFile (user.file) == Op::failed && p->canUndo() && p->canRedo(),
           "edges: refused write and bad load leave both stacks");
    p->undo();
    check (! p->canUndo() && pm.selection() == factory && juce::exactlyEqual (width->getValue(), initial),
           "edges: two pre-save wheel changes form one Undo");
    p->redo();
    check (pm.selection() == user && ! pm.isDirty() && juce::exactlyEqual (width->getValue(), middle),
           "edges: wheel Redo returns to the known reference despite damaged bytes");

    const auto twin = dir.getChildFile ("Twin" + Manager::fileSuffix());
    check (twin.replaceWithData (bytes.getData(), bytes.getSize()) && pm.loadFile (twin) == Op::completed
           && ! p->canRedo() && pm.selection().file == twin,
           "edges: a same-sound identity switch still invalidates stale Redo");
    p->undo();
    check (! p->canUndo() && pm.selection() == factory, "edges: same sound added no load step");
    p->redo();
    check (pm.selection() == user && ! pm.isDirty(), "edges: only Save may relabel the old endpoint");

    // A queued Save executes on the slot the preceding command selected.
    // The subsequent switch must see the association before it runs.
    p->abSwitchTo (1);
    editWidth (*p, 0.25f);
    p->abSwitchTo (0);
    {
        Processor::ScopedUserTransaction tx (*p);
        p->abSwitchTo (1);
        check (pm.saveUser ("Queued") == Op::deferred && p->abActiveSlot() == 0,
               "edges: write follows the switch in the existing queue");
        p->abSwitchTo (0);
    }
    check (p->abActiveSlot() == 0 && pm.selection() == user, "edges: queued Save did not retag A");
    p->undo();
    p->redo();
    check (pm.selection() == user && ! pm.isDirty(), "edges: A's saved point survived");
    p->abSwitchTo (1);
    const auto queued = pm.selection();
    check (pm.currentName() == "Queued" && ! pm.isDirty(), "edges: actual destination B is clean");
    p->undo();
    check (pm.selection() == factory && ! p->canUndo(), "edges: B's earlier endpoint is still Factory");
    p->redo();
    check (pm.selection() == queued && ! pm.isDirty(), "edges: B's Redo returns to the queued Save");

    juce::MemoryBlock session;
    p->getStateInformation (session);
    editWidth (*p, 0.5f);
    p->setStateInformation (session.getData(), (int) session.getSize());
    check (pm.saveUser ("After Restore") == Op::completed && ! p->canUndo() && ! p->canRedo(),
           "edges: Save cannot recreate discarded project history");
}

// Confirmed overwrite of an existing entry versus a byte-identical sibling.
// Never infer storage semantics from the OS, a folded string or the sound.
static void checkReplacementSpelling (const char* folderName, const juce::String& initial,
                                      const juce::String& replacement)
{
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile (folderName);
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    auto p = std::make_unique<Processor>();
    p->prepareToPlay (48000.0, 128);
    auto& pm = p->getPresets();
    using Op = Manager::OpResult;
    check (pm.saveUser (initial) == Op::completed, "spelling: seed the original user entry");
    const auto original = pm.selection().file;
    const auto target = dir.getChildFile (replacement + Manager::fileSuffix());
    const auto originalBytes = read (original);
    const auto rowFor = [] (Manager& manager, const juce::File& expected)
    {
        if (manager.currentIndex() < 0 || manager.currentIndex() >= manager.entries().size()) return false;
        const auto& row = manager.entries().getReference (manager.currentIndex());
        return ! row.isFactory && row.file.getFullPathName() == expected.getFullPathName()
            && manager.selection().file.getFullPathName() == row.file.getFullPathName()
            && manager.currentName() == row.name;
    };
    check (rowFor (pm, original), "spelling: exact initial directory row");
    const auto direct = Manager::encodeSelection (pm.selection());
    check (direct.userFile == original.getFileName()
           && Manager::decodeSelection (direct.kind, direct.factoryId, direct.userFile) == pm.selection(),
           "spelling: direct user file stays portable and exact");
    // The wire rule must also work when the other directory is offline.
    // A case-insensitive JUCE File comparison cannot prove it is this folder.
    const auto otherParent = dir.getSiblingFile (dir.getFileName().toUpperCase());
    const Manager::Selection outside { Manager::Selection::Kind::userFile, {},
                                       otherParent.getChildFile (original.getFileName()) };
    const auto external = Manager::encodeSelection (outside);
    check (outside != pm.selection() && external.userFile == outside.file.getFullPathName()
           && Manager::decodeSelection (external.kind, external.factoryId, external.userFile) == outside,
           "spelling: preserve a different parent spelling through a project");
    const auto before = pm.baseline();
    const auto width = [] (Processor& owner) { return owner.getAPVTS().getParameter (pid::width); };
    const auto oldValue = width (*p)->getValue();
    check (! juce::exactlyEqual (oldValue, 0.25f), "spelling: different parameter endpoints");
    p->abCopyToOther();

    storage::Directory folder;
    check (folder.prepare (dir, 0), "spelling: pin the private storage");
    storage::Handle oldFile, nextFile;
    storage::Identity oldId, nextId;
    check (folder.pin (original.getFileName(), oldFile, oldId, nullptr, 0) == storage::Kind::present,
           "spelling: original entry exists");
    const bool alias = target.existsAsFile();
    if (! alias)
        check (target.replaceWithData (originalBytes.getData(), originalBytes.getSize()),
               "spelling: create a distinct byte-identical sibling where supported");
    check (folder.pin (target.getFileName(), nextFile, nextId, nullptr, 0) == storage::Kind::present,
           "spelling: proposed replacement exists");
    const bool same = oldId == nextId;
    check (same == alias, "spelling: native file identities agree with lookup before sibling creation");
    std::printf ("spelling: %s %s\n", folderName, same ? "same entry" : "distinct entries");
    check (read (target) == originalBytes, "spelling: bytes alone cannot establish identity");
    width (*p)->beginChangeGesture();
    width (*p)->setValueNotifyingHost (0.25f);
    width (*p)->endChangeGesture();
    p->pollUndoCoalesce();
    const auto plan = Manager::inspectSave (replacement);
    check (Manager::needsReplacement (plan), "spelling: replacement required");
    check (pm.saveUser (plan, {}) == Op::completed && ! pm.isDirty(),
           "spelling: confirmed write completed");
    const auto after = pm.baseline();
    const auto written = read (target);
    // Identify the row by the new file number, independently of its spelling.
    const auto publishedRow = [&]
    {
        storage::Handle installed;
        storage::Identity published;
        if (folder.pin (target.getFileName(), installed, published, nullptr, 0) != storage::Kind::present
            || published == nextId) return juce::File();
        for (const auto& entry : pm.entries())
        {
            if (entry.isFactory) continue;
            storage::Handle observed;
            storage::Identity row;
            if (folder.pin (entry.file.getFileName(), observed, row, nullptr, 0) == storage::Kind::present
                && row == published)
                return entry.file;
        }
        return juce::File();
    };
    const auto published = publishedRow();
    check (published != juce::File() && rowFor (pm, published), "spelling: exact installed row selected");
    check (after != before && written != originalBytes && read (original) == (same ? written : originalBytes),
           "spelling: only the confirmed destination changed");
    const auto oldSound = [&] (Processor& x) {
        auto& m = x.getPresets();
        return juce::exactlyEqual (width (x)->getValue(), oldValue)
            && m.selection().kind == Manager::Selection::Kind::userFile
            && rowFor (m, same ? published : original)
            && m.baseline() == (same ? after : before) && m.isDirty() == same;
    };

    juce::MemoryBlock session;
    std::thread host ([&] { p->getStateInformation (session); });
    host.join();
    auto restored = std::make_unique<Processor>();
    restored->setStateInformation (session.getData(), (int) session.getSize());
    check (rowFor (restored->getPresets(), published) && ! restored->getPresets().isDirty(),
           "spelling: active project row and reference");
    restored->abSwitchTo (1);
    check (oldSound (*restored), "spelling: inactive slot in the project snapshot");
    p->abSwitchTo (1);
    check (oldSound (*p), "spelling: inactive slot after switching");
    p->undo();
    check (pm.selection().kind == Manager::Selection::Kind::factory && ! pm.isDirty(),
           "spelling: B Copy Undo preserves the factory");
    p->redo();
    check (oldSound (*p), "spelling: whole B Copy Redo has the right file reference");
    p->abSwitchTo (0);
    p->undo();
    check (oldSound (*p), "spelling: Undo keeps the original sound against the right file");
    p->redo();
    check (juce::exactlyEqual (width (*p)->getValue(), 0.25f)
           && pm.baseline() == after && ! pm.isDirty() && rowFor (pm, published),
           "spelling: Redo selects the actual saved position even for a distinct sibling");
    check (read (target) == written && read (original) == (same ? written : originalBytes),
           "spelling: switching and history never rewrite either file");
    // Save the original sound using the other spelling. On a folding
    // volume the entry may have kept or changed case at the first commit.
    width (*p)->setValueNotifyingHost (oldValue);
    check (pm.saveUser (initial) == Op::completed && ! pm.isDirty() && pm.baseline() == before,
           "spelling: second write with the initial spelling");
    const auto lastFile = pm.selection().file;
    check (rowFor (pm, lastFile), "spelling: second write is tied to a real catalog entry");
    p->abSwitchTo (1);
    check (rowFor (pm, lastFile) && pm.baseline() == before && ! pm.isDirty(),
           "spelling: repeated changes keep the original slot usable");
    p->abSwitchTo (0);
    p->undo();
    check (rowFor (pm, lastFile) && ! pm.isDirty(), "spelling: old position matches the second write");
    p->redo();
    check (rowFor (pm, lastFile) && pm.isDirty() && pm.baseline() == before,
           "spelling: manual Redo stays dirty against the last save");
    if (! same)
    {
        check (read (target) == written, "spelling: sibling still untouched");
        p->undo();
        const auto matching = read (lastFile);
        check (p->canRedo() && ! pm.isDirty() && rowFor (pm, lastFile)
               && target.replaceWithData (matching.getData(), matching.getSize()),
               "spelling: equal sounds in two distinct rows, one Redo pending");
        check (pm.loadFile (target) == Op::completed && ! pm.isDirty()
               && rowFor (pm, target) && ! p->canRedo(),
               "spelling: changing just the row still retires stale Redo");
        check (target.deleteFile() && lastFile.existsAsFile(), "spelling: remove only the current sibling");
        pm.refresh();
        check (pm.currentIndex() == -1 && ! pm.isDirty(),
               "spelling: a vanished selection never ticks the surviving sibling");
    }
    p->releaseResources();
}

static void run()
{
    checkSaveTiming();
    checkSavedPosition();
    checkLocalSaveReference();
    checkReplacementHistory (true);
    checkReplacementHistory (false);
    checkSavedSlots();
    checkReplacementSpelling ("replace-case", "Pulse", "pulse");
    checkReplacementSpelling ("replace-normalisation",
                              juce::String ("Cafe") + juce::String::charToString (0x301),
                              juce::String ("Caf") + juce::String::charToString (0xe9));
    checkSavedCommandBoundaries();
    std::printf ("Preset replacement: direct file identity, explicit choice and queued Save ownership\n");
    const auto dir = state_test_filesystem::temporaryDirectory.getChildFile ("replace-choice");
    check (dir.createDirectory().wasOk(), "private preset directory created");
    const juce::ScopedValueSetter<juce::File> scope (Manager::testPresetDirectory(), dir);
    storageControls (dir);
    auto owner = std::make_unique<Processor>();
    owner->prepareToPlay (48000.0, 128);
    auto& pm = owner->getPresets();
    using Op = Manager::OpResult;
    const juce::String name ("Wide Master");
    const auto file = dir.getChildFile (name + Manager::fileSuffix());

    check (! Manager::inspectSave ("  ") && ! Manager::inspectSave ("bad/name"),
           "neither a blank name nor an invalid name becomes a different destination");
    check (! Manager::needsReplacement (Manager::inspectSave (name)) && ! file.exists(),
           "a factory row alone has no user collision");
    check (pm.saveUser ("  Wide Master  ") == Op::completed && file.existsAsFile()
           && pm.currentName() == name && pm.currentIndex() >= 10, "one-step new name selects the user row");
    const auto original = read (file);
    const auto alias = dir.getChildFile ("WIDE MASTER.anamorph");
    check (Manager::needsReplacement (Manager::inspectSave ("WIDE MASTER")) == alias.existsAsFile(),
           "case aliases follow the actual file system");
    {
        const auto composed = juce::String ("Test-") + juce::String::charToString (0xe9);
        const auto decomposed = juce::String ("Test-e") + juce::String::charToString (0x301);
        const auto first = dir.getChildFile (composed + Manager::fileSuffix());
        check (first.replaceWithText ("not XML") && Manager::needsReplacement (Manager::inspectSave (composed)),
               "a malformed but readable user file still needs a choice without parsing");
        check (Manager::needsReplacement (Manager::inspectSave (decomposed))
               == dir.getChildFile (decomposed + Manager::fileSuffix()).existsAsFile(),
               "Unicode aliases use actual volume semantics");
        first.deleteFile();
    }

    auto* width = owner->getAPVTS().getParameter (pid::width);
    const auto edit = [&] (float value) {
        width->beginChangeGesture();
        width->setValueNotifyingHost (value);
        width->endChangeGesture();
        owner->pollUndoCoalesce();
    };
    edit (0.25f);
    const auto intended = std::bit_cast<std::uint32_t> (width->getValue());
    int starts = 0, captures = 0, saves = 0, metadata = 0;
    auto effects = [&] { return std::array<int, 4> { starts, captures, saves, metadata }; };
    pm.onAboutToSave = [&, old = pm.onAboutToSave] { ++starts; if (old) old(); };
    pm.beforeStateCapture = [&, old = pm.beforeStateCapture] { ++captures; if (old) old(); };
    pm.onSaved = [&, old = pm.onSaved] { ++saves; if (old) old(); };
    pm.onMetaChanged = [&, old = pm.onMetaChanged] (auto change) { ++metadata; if (old) old (change); };
    const auto initial = effects();

    std::unique_ptr<juce::AudioProcessorEditor> window (owner->createEditor());
    auto& editor = dynamic_cast<Editor&> (*window);
    auto* save = find<juce::Button> (editor, [] (auto& b) { return b.getButtonText() == "Save"; });
    check (save != nullptr, "the actual Save button exists");
    if (! save) return;
    auto& panel = *save->getParentComponent();
    auto* field = find<juce::TextEditor> (panel, [] (auto&) { return true; });
    check (field != nullptr, "the actual name field exists");
    if (! field) return;
    const juce::Range<int> selection { 2, 6 };
    const auto open = [&] {
        editor.showSavePreset (true);
        field->setText ("  Wide Master  ", false);
        field->setHighlightedRegion (selection);
        save->onClick();
        presetChoice::Buttons buttons (*field);
        const bool ready = buttons.matches (name);
        check (ready, "trimmed target shown with Replace on the left and Cancel on the right");
        return buttons;
    };

    editor.showSavePreset (true);
    const auto originalBounds = save->getBounds();
    const auto question = open();
    if (! question.matches (name)) return;
    checkSaveAnimations (editor, *save, question);
    check (question.replace->getLocalBounds() == save->getLocalBounds()
           && question.cancel->getLocalBounds() == save->getLocalBounds(),
           "both choices preserve Save's target size");
    auto stale = question.replace->onClick;
    check (! originalBounds.intersects (question.replace->getBoundsInParent().translated (
              question.replace->getParentComponent()->getX(), question.replace->getParentComponent()->getY())),
           "a second click at the original Save location misses Replace");
    save->onClick();
    check (static_cast<juce::Component*> (question.replace.getComponent())->keyPressed (juce::KeyPress (juce::KeyPress::returnKey))
           && effects() == initial && pm.isDirty() && read (file) == original,
           "An unbound Return, a duplicate Save and opening the question have no backend effects");
    if (! question.matches (name)) return;
    question.cancel->onClick();
    editor.stepMicroAnims (0.016);
    check (question.replace == nullptr && question.cancel == nullptr, "cancel retired both temporary actions");
    check (panel.isVisible() && field->isVisible() && field->getText() == "  Wide Master  "
           && field->getHighlightedRegion() == selection && effects() == initial,
           "Cancel restores exact entry and selection without submitting");
    const auto other = open();
    if (! other.matches (name)) return;
    stale();
    check (effects() == initial && read (file) == original && presetChoice::Buttons (*field).matches (name),
           "a stale Replace never authorizes a later question for the same path");
    if (! other.matches (name)) return;
    check (other.cancel->getParentComponent()->keyPressed (juce::KeyPress (juce::KeyPress::escapeKey))
           && field->isVisible() && effects() == initial, "Escape returns to editing");
    const auto edited = open();
    if (! edited.matches (name)) return;
    field->setText ("Another", false);
    edited.replace->onClick();
    check (field->isVisible() && field->getText() == "Another" && ! dir.getChildFile ("Another.anamorph").exists()
           && effects() == initial && read (file) == original, "editing invalidates the unsubmitted approval");
    auto pending = open();
    if (! pending.matches (name)) return;
    {
        Processor::ScopedUserTransaction tx (*owner);
        pending.replace->onClick();
        check (! save->isEnabled() && effects() == initial, "deferred Replace owns a single pending attempt");
        check (file.deleteFile(), "removed the observed revision before admission");
    }
    check (field->isVisible() && save->isEnabled() && ! file.exists() && effects() == initial && pm.isDirty(),
           "removal during deferral never converts replace into create");
    check (file.replaceWithData (original.getData(), original.getSize()), "restored the fixture bytes");
    const auto retryBounds = save->getBounds();
    save->onClick();
    const presetChoice::Buttons retry (*field);
    check (retry.matches (name), "retry requires a new question");
    if (! retry.matches (name)) return;
    check (! retryBounds.intersects (panel.getLocalArea (retry.replace.getComponent(),
                                                         retry.replace->getLocalBounds())),
           "the taller failure panel also keeps a second Save click away from Replace");
    retry.cancel->onClick();
    auto newSource = Manager::inspectSave (name);
    {
        storage::Directory root;
        storage::Stage changedFile { root, ".changed-control.tmp", {} };
        check (root.open (dir) && changedFile.write (original)
               && changedFile.commit (file.getFileName(), true) && read (file) == original,
               "same bytes installed as a new revision");
    }
    check (pm.saveUser (newSource, {}) == Op::failed && effects() == initial,
           "an identical-byte replacement still revokes the choice");
    newSource.reset();

    auto changed = Manager::inspectSave (name);
    const auto stamp = file.getLastModificationTime();
    {
        juce::FileOutputStream out (file);
        check (out.setPosition (0) && out.writeByte ('!'), "edited a single byte in place");
        out.flush();
    }
    check (file.setLastModificationTime (stamp) && file.getSize() == (juce::int64) original.getSize()
           && file.getLastModificationTime() == stamp && read (file) != original,
           "same length and time still contain different bytes");
    check (pm.saveUser (changed, {}) == Op::failed && effects() == initial,
           "exact bytes reject the in-place edit before any capture");
    changed.reset();

    const auto beforeCapture = pm.beforeStateCapture;
    auto late = Manager::inspectSave (name);
    pm.beforeStateCapture = [&] {
        beforeCapture();
        juce::FileOutputStream out (file);
        check (out.setPosition (0) && out.writeByte ('?'), "late writer edited after admission");
        out.flush();
    };
    int refused = 0;
    const auto result = pm.saveUser (late, [&] (Result r) { if (r == Result::changed) ++refused; });
    pm.beforeStateCapture = beforeCapture;
    late.reset();
    const auto beforeCommit = result == Op::failed && refused == 1 && starts == 1 && captures == 1 && ! saves
                           && ! metadata && pm.isDirty() && file.loadFileAsString().startsWithChar ('?');
    check (beforeCommit,
           "final revision check protects a change after capture started");
    if (! beforeCommit) return;
    const auto noFile = Manager::inspectSave ("Late");
    const auto rival = dir.getChildFile ("Late.anamorph");
    check (rival.replaceWithText ("someone else") && pm.saveUser (noFile, {}) == Op::failed
           && rival.loadFileAsString() == "someone else" && starts == 1 && captures == 1,
           "creation never inherits permission to replace");

   #if ! JUCE_WINDOWS
    {
        const auto folder = dir.getChildFile ("Original");
        const auto moved = dir.getChildFile ("Relocated");
        const juce::ScopedValueSetter<juce::File> otherRoot (Manager::testPresetDirectory(), folder);
        const auto absent = Manager::inspectSave ("Pending");
        check (folder.moveFileTo (moved) && folder.createDirectory().wasOk(),
               "another directory replaced the original parent");
        check (pm.saveUser (absent, {}) == Op::failed && starts == 1 && captures == 1
               && folder.getNumberOfChildFiles (juce::File::findFiles) == 0
               && moved.getNumberOfChildFiles (juce::File::findFiles) == 0,
               "a matching absent leaf cannot transfer admission between directories");
    }
   #endif
    const auto large = dir.getChildFile ("Large.anamorph");
    juce::MemoryBlock oversized ((size_t) Manager::maxPresetBytes + 1, true);
    check (large.replaceWithData (oversized.getData(), oversized.getSize())
           && pm.saveUser (Manager::inspectSave ("Large"), {}) == Op::failed && starts == 1,
           "an oversized target cannot be inspected or replaced");
   #if ! JUCE_WINDOWS
    const auto link = dir.getChildFile ("Link.anamorph");
    check (::symlink (file.getFullPathName().toRawUTF8(), link.getFullPathName().toRawUTF8()) == 0
           && pm.saveUser (Manager::inspectSave ("Link"), {}) == Op::failed && link.isSymbolicLink(),
           "a symbolic link is never followed for replacement");
    link.deleteFile();
    check (::link (file.getFullPathName().toRawUTF8(), link.getFullPathName().toRawUTF8()) == 0
           && pm.saveUser (Manager::inspectSave ("Wide Master"), {}) == Op::failed
           && pm.saveUser (Manager::inspectSave ("Link"), {}) == Op::failed && starts == 1,
           "multiple hard links make the destination ambiguous");
    link.deleteFile();
   #endif

    pending = open();
    if (! pending.matches (name)) return;
    auto duplicate = pending.replace->onClick;
    {
        Processor::ScopedUserTransaction tx (*owner);
        pending.replace->onClick();
        duplicate();
        editor.showSavePreset (false);
        editor.showSavePreset (true);
        field->setText ("Newer dialog", false);
    }
    check (field->getText() == "Newer dialog" && panel.isVisible() && field->isVisible() && save->isEnabled(),
           "dismissal retires only UI ownership of an already queued replacement");
    check (starts == 2 && captures == 2 && saves == 1 && metadata == 1 && ! pm.isDirty()
           && pm.currentName() == name && read (file) != original,
           "one confirmed replacement captures, writes and publishes exactly once");
    edit (0.7f);
    check (pm.loadFile (file) == Op::completed
           && std::bit_cast<std::uint32_t> (width->getValue()) == intended,
           "reopening the saved preset restores exact edited Width bits");

    pending = open();
    if (! pending.matches (name)) return;
    auto afterDeath = pending.replace->onClick;
    const auto finalEffects = effects();
    owner->editorBeingDeleted (window.get());
    window.reset();
    afterDeath();
    check (effects() == finalEffects, "detached dialog choice cannot reach the writer");
    owner->releaseResources();
}
}
