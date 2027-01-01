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

static void run()
{
    checkReplacementHistory (true);
    checkReplacementHistory (false);
    checkSavedSlots();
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
