// Controlled Win32 messages target only the test process's own editor.
#include "PluginEditor.h"
#include "preset_choice_fixture.h"

#ifndef NOMINMAX
 #define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
 #define WIN32_LEAN_AND_MEAN 1
#endif
#include <windows.h>

#include <bit>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <tuple>

#if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
 #include <juce_gui_basics/native/juce_WindowsHooks_windows.h>
 #include <array>
 #include <cstring>
 #include <optional>
#endif

#if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION) && defined (ANAMORPH_WINDOWS_CONFIRMATION_TEST)
namespace
{
constexpr unsigned mainReturn = 0;
constexpr unsigned keypadEnter = 1u << 24;
constexpr LPARAM keyFlags (unsigned identity, bool down, bool repeat = false, unsigned scan = 0x1c)
{
    return static_cast<LPARAM> (1u | (scan << 16) | identity
                                | ((! down || repeat) ? 1u << 30 : 0u) | (! down ? 1u << 31 : 0u));
}

struct Fixture
{
    enum class Dispatch { constructed, jucePump, hostPump, juceSystemPump };

    explicit Fixture (Dispatch mode = Dispatch::constructed) : dispatchMode (mode) {}

    Dispatch dispatchMode;
    int checks = 0;
    HWND nativeFenceWindow = nullptr;
    unsigned nativeFenceSerial = 0;
    bool nativeFenceObserved = false;
    const MSG* dispatchingMessage = nullptr;

    void require (bool condition, const char* observation)
    {
        ++checks;
        if (! condition) throw std::runtime_error (observation);
    }

    template<class Component>
    Component& requireComponent (Component* component, const char* observation)
    {
        ++checks;
        if (component == nullptr) throw std::runtime_error (observation);
        return *component;
    }

    void dispatchNative (MSG& message)
    {
       #if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
        if (dispatchMode == Dispatch::jucePump)
        {
            const juce::ScopedValueSetter<const MSG*> dispatch (dispatchingMessage, &message);
            juce::detail::dispatchWindowsConfirmationMessageForTesting (&message);
            return;
        }
        if (dispatchMode == Dispatch::constructed && message.wParam == VK_RETURN
            && (message.message == WM_KEYDOWN || message.message == WM_KEYUP))
        {
            const juce::ScopedValueSetter<const MSG*> dispatch (dispatchingMessage, &message);
            juce::detail::admitWindowsConfirmationMessageForTesting (&message);
            return;
        }
       #endif
        TranslateMessage (&message);
        const juce::ScopedValueSetter<const MSG*> dispatch (dispatchingMessage, &message);
        DispatchMessageW (&message);
    }

    template<class Ready>
    bool pumpUntil (Ready ready)
    {
        const auto deadline = juce::Time::getMillisecondCounterHiRes() + 3000.0;
        while (! ready() && juce::Time::getMillisecondCounterHiRes() < deadline)
        {
           #if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
            if (dispatchMode == Dispatch::juceSystemPump)
            {
                if (! juce::detail::runWindowsConfirmationPumpForTesting())
                    MsgWaitForMultipleObjectsEx (0, nullptr, 10, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
                continue;
            }
           #endif
            MSG message {};
            if (PeekMessageW (&message, nullptr, 0, 0, PM_REMOVE))
            {
                if (message.message == WM_QUIT) throw std::runtime_error ("unexpected quit in Win32 replay");
                if (message.message == WM_NULL && message.hwnd == nativeFenceWindow
                    && message.wParam == nativeFenceSerial && message.lParam == 0x416e6174)
                    nativeFenceObserved = true;
                dispatchNative (message);
            }
            else
            {
                MsgWaitForMultipleObjectsEx (0, nullptr, 10, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
            }
        }
        return ready();
    }

    void nativeFence (HWND window)
    {
        nativeFenceWindow = window;
        nativeFenceObserved = false;
        require (PostMessageW (window, WM_NULL, ++nativeFenceSerial, 0x416e6174) != FALSE,
                 "posted native queue witness to the owned HWND");
        require (pumpUntil ([&] { return nativeFenceObserved; }), "owned native queue witness arrived");
        nativeFenceWindow = nullptr;
    }

    void saveFences()
    {
        // Both boundaries must complete even for an intended rejection.
        struct Fence { bool secondPosted = false, complete = false; };
        auto fence = std::make_shared<Fence>();
        require (juce::MessageManager::callAsync ([fence] {
            fence->secondPosted = juce::MessageManager::callAsync ([fence] { fence->complete = true; });
            if (! fence->secondPosted) fence->complete = true;
        }), "first Save command fence was posted");
        require (pumpUntil ([&] { return fence->complete; }) && fence->secondPosted,
                 "both asynchronous Save command fences completed");
    }
};

template<class T, class Predicate>
T* findComponent (juce::Component& root, Predicate matches)
{
    if (auto* component = dynamic_cast<T*> (&root); component != nullptr && matches (*component)) return component;
    for (auto* child : root.getChildren())
        if (auto* component = findComponent<T> (*child, matches)) return component;
    return nullptr;
}

struct Window
{
    using Effects = std::tuple<int, int, int, int, int>;
    Fixture& test;
    AnamorphAudioProcessor processor;
    std::unique_ptr<juce::DocumentWindow> frame;
    juce::TextEditor* field = nullptr;
    int returns = 0, clicks = 0, capture = 0, writes = 0, metadata = 0;

    explicit Window (Fixture& fixture) : test (fixture)
    {
        processor.prepareToPlay (48000.0, 128);
        auto& presets = processor.getPresets();
        presets.beforeStateCapture = [this, previous = presets.beforeStateCapture] {
            ++capture;
            if (previous) previous();
        };
        presets.onSaved = [this, previous = presets.onSaved] {
            ++writes;
            if (previous) previous();
        };
        presets.onMetaChanged = [this, previous = presets.onMetaChanged] (auto change) {
            ++metadata;
            if (previous) previous (change);
        };
    }

    ~Window()
    {
        close();
        processor.releaseResources();
    }

    AnamorphAudioProcessorEditor& editor() const
    {
        return *static_cast<AnamorphAudioProcessorEditor*> (frame->getContentComponent());
    }

    HWND hwnd() const
    {
        if (frame == nullptr || frame->getPeer() == nullptr) return nullptr;
        return static_cast<HWND> (frame->getPeer()->getNativeHandle());
    }

    bool focus()
    {
        frame->toFront (true);
        SetForegroundWindow (hwnd());
        SetFocus (hwnd());
        const auto focused = test.pumpUntil ([&] { return GetFocus() == hwnd() && frame->getPeer()->isFocused(); });
        if (! focused)
            std::fprintf (stderr, "Win32 focus unavailable: owned HWND=%p, focus=%p, foreground=%p, peer focused=%d\n",
                          static_cast<void*> (hwnd()), static_cast<void*> (GetFocus()),
                          static_cast<void*> (GetForegroundWindow()), static_cast<int> (frame->getPeer()->isFocused()));
        return focused;
    }

    bool open()
    {
        frame = std::make_unique<juce::DocumentWindow> ("Anamorph Win32 Save regression", juce::Colours::black, 0);
        frame->setUsingNativeTitleBar (true);
        frame->setContentOwned (processor.createEditor(), true);
        frame->centreWithSize (frame->getWidth(), frame->getHeight());
        frame->setVisible (true);
        DWORD nativeProcess = 0;
        test.require (hwnd() != nullptr && GetWindowThreadProcessId (hwnd(), &nativeProcess) == GetCurrentThreadId()
                      && nativeProcess == GetCurrentProcessId(), "Win32 handle belongs to this test thread and process");
        if (! focus()) return false;

        auto& button = test.requireComponent (
            findComponent<juce::Button> (editor(), [] (const auto& b) { return b.getButtonText() == "Save"; }),
            "actual product Save button exists");
        auto& parent = test.requireComponent (button.getParentComponent(), "actual product Save button has a parent");
        auto& text = test.requireComponent (
            findComponent<juce::TextEditor> (parent, [] (const auto&) { return true; }),
            "actual product Save TextEditor exists");
        test.require (text.onReturnKey != nullptr && button.onClick != nullptr, "existing TextEditor and Save callbacks exist");
        text.onReturnKey = [this, previous = text.onReturnKey] { ++returns; previous(); };
        button.onClick = [this, previous = button.onClick] { ++clicks; previous(); };
        field = &text;
        return true;
    }

    void close()
    {
        if (frame == nullptr) return;
        if (auto* content = static_cast<AnamorphAudioProcessorEditor*> (frame->getContentComponent()))
            processor.editorBeingDeleted (content);
        frame->clearContentComponent();
        frame.reset();
        field = nullptr;
    }

    void openDialog (const juce::String& name)
    {
        editor().showSavePreset (true);
        test.require (test.pumpUntil ([&] { return field->isShowing() && field->hasKeyboardFocus (false); }),
                      "actual Save field owns the keyboard focus");
        field->setText (name, false);
        field->moveCaretToEnd();
    }

    void send (unsigned identity, bool down, bool repeat = false) const
    {
       #if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
        MSG message {};
        message.hwnd = hwnd();
        message.message = down ? WM_KEYDOWN : WM_KEYUP;
        message.wParam = VK_RETURN;
        message.lParam = keyFlags (identity, down, repeat);
        juce::detail::admitWindowsConfirmationMessageForTesting (&message);
       #else
        SendMessageW (hwnd(), down ? WM_KEYDOWN : WM_KEYUP, VK_RETURN, keyFlags (identity, down, repeat));
       #endif
    }

    void queue (UINT message, WPARAM key, LPARAM flags) const
    {
        test.require (PostMessageW (hwnd(), message, key, flags) != FALSE, "queued message targets the owned HWND");
    }

    auto effects() const { return Effects { returns, clicks, capture, writes, metadata }; }
    static Effects oneSave (const Effects& before)
    {
        const auto [r, c, a, w, m] = before;
        return { r + 1, c + 1, a + 1, w + 1, m + 1 };
    }

    auto file (const juce::String& name) const
    {
        return anamorph::PresetManager::presetDirectory().getChildFile (name + ".anamorph");
    }

    auto bytes (const juce::File& path) const
    {
        juce::MemoryBlock blob;
        test.require (path.loadFileAsData (blob) && ! blob.isEmpty(), "read exact test-owned preset bytes");
        return blob;
    }

    void width (float value)
    {
        auto* parameter = processor.getAPVTS().getParameter (pid::width);
        parameter->beginChangeGesture();
        parameter->setValueNotifyingHost (value);
        parameter->endChangeGesture();
        processor.pollUndoCoalesce();
    }

    void awaitSave (const juce::File& expected, const Effects& before, const juce::MemoryBlock* seed = nullptr)
    {
        test.saveFences();
        if (seed != nullptr)
        {
            const auto [r, c, a, w, m] = before;
            test.require (effects() == Effects { r + 1, c + 1, a, w, m } && bytes (expected) == *seed,
                          "the fresh native press opened a question without capturing or writing");
            presetChoice::confirm (test, *field, expected.getFileNameWithoutExtension());
            test.saveFences();
        }
        test.require (test.pumpUntil ([&] { return effects() == oneSave (before) && expected.existsAsFile()
                                                  && ! field->isShowing(); }),
                      "exactly one posted Return, click, capture, file write and metadata update closed the original dialog");
    }
};

struct KeyWitness final : juce::KeyListener
{
    explicit KeyWitness (juce::TextEditor& field) : target (&field) { field.addKeyListener (this); }
    ~KeyWitness() override { if (target != nullptr) target->removeKeyListener (this); }

    bool keyPressed (const juce::KeyPress& key, juce::Component*) override
    {
        if (key.isKeyCode (juce::KeyPress::returnKey))
        {
            ++returns;
            if (onReturn) onReturn();
        }
        return false;
    }

    bool keyStateChanged (bool down, juce::Component*) override
    {
        ++(down ? downs : ups);
        return false;
    }

    juce::Component::SafePointer<juce::TextEditor> target;
    std::function<void()> onReturn;
    int returns = 0, downs = 0, ups = 0;
};

void queuedRelease (Window& window, unsigned opener, unsigned other, const juce::String& name)
{
    auto& test = window.test;
    auto& presets = window.processor.getPresets();
    const auto path = window.file (name);
    window.width (0.25f);
    test.require (presets.saveUser (name) == anamorph::PresetManager::OpResult::completed, "seeded the existing preset");
    const auto previous = window.bytes (path);
    window.width (0.75f);
    const auto* width = window.processor.getAPVTS().getParameter (pid::width);
    const auto savedWidthBits = std::bit_cast<std::uint32_t> (width->getValue());
    test.require (presets.isDirty(), "current state differs from the seeded file");

    const juce::detail::ScopedWindowsConfirmationAsyncSample laterPhysicalDown (true);
    window.send (opener, true);
    window.openDialog (name);
    KeyWitness witness (*window.field);
    const auto before = window.effects();
    const auto countFiles = [&] { return path.getParentDirectory().findChildFiles (juce::File::findFiles, false, "*.anamorph").size(); };
    const auto initialFiles = countFiles();
    SendMessageW (window.hwnd(), WM_KEYUP, VK_SPACE, keyFlags (0, false, false, 0x39));
    window.send (opener, true, true);
    window.send (other, true);
    window.send (opener, false);
    window.send (other, true, true);
    const auto witnessed = witness.returns;
    test.require (witnessed >= 3 && witness.ups >= 2,
                  "unrelated release, native repeats, overlapping down and opening-key release reached the actual field");
    test.saveFences();
    test.require (window.effects() == before && window.bytes (path) == previous && countFiles() == initialFiles
                  && window.field->isShowing(), "rejection preserved callbacks, the seeded bytes, the file count and the dialog");

    window.field->setText (name.dropLastCharacters (1), false);
    window.field->moveCaretToEnd();
    int rawReturns = 0, duplicateReturns = 0;
    const auto returnFlags = keyFlags (opener, true);
    witness.onReturn = [&] {
        const auto* message = test.dispatchingMessage;
        if (message == nullptr || message->hwnd != window.hwnd() || message->lParam != returnFlags)
            return;
        if (message->message == WM_KEYDOWN && message->wParam == VK_RETURN)
            ++rawReturns;
        if (message->message == WM_CHAR && message->wParam == '\r')
            ++duplicateReturns;
    };
    // All messages are queued before pumping. The logical async sample remains
    // down throughout, reproducing the later native press on a blocked UI thread.
    window.queue (WM_CHAR, 'z', keyFlags (0, true, false, 0x2c));
    window.queue (WM_KEYUP, VK_RETURN, keyFlags (other, false));
    window.queue (WM_KEYDOWN, VK_RETURN, returnFlags);
    window.queue (WM_CHAR, '\r', returnFlags);
    window.queue (WM_KEYUP, VK_RETURN, keyFlags (opener, false));
    // TranslateMessage runs during pumping, so its own character is queued
    // after this already-posted fence and cannot count as our explicit duplicate.
    test.nativeFence (window.hwnd());
    witness.onReturn = {};
    test.require (duplicateReturns == 1, "the explicitly queued duplicate Return reached the Save field");
    test.nativeFence (window.hwnd()); // Also cross any character posted by TranslateMessage.
    test.require (witness.returns > witnessed && witness.ups >= 4,
                  "both releases reached the product field alongside the Return deliveries");
    window.awaitSave (path, before, &previous);
    test.require (rawReturns == 1, "the separately witnessed raw Return reached the Save field");
    test.require (witness.returns > witnessed && window.bytes (path) != previous && countFiles() == initialFiles,
                  "the fresh raw press reached the field, kept queued text, and overwrote only the intended file");
    window.width (0.25f);
    test.require (std::bit_cast<std::uint32_t> (width->getValue()) != savedWidthBits,
                  "changed Width before proving the preset reopens the saved state");
    test.require (presets.loadFile (path) == anamorph::PresetManager::OpResult::completed,
                  "reopened the exact saved preset");
    test.require (std::bit_cast<std::uint32_t> (width->getValue()) == savedWidthBits,
                  "recalled Width matches the exact saved bits");
}

void hostOfferAndReentry (Window& window)
{
    auto& test = window.test;
    const juce::String name = "Windows host offer";
    const auto path = window.file (name);
    window.send (keypadEnter, true);
    window.openDialog (name);
    KeyWitness witness (*window.field);
    const auto before = window.effects();
    window.queue (WM_CHAR, 'q', keyFlags (0, true, false, 0x10));
    MSG pending {};
    test.require (PeekMessageW (&pending, window.hwnd(), WM_CHAR, WM_CHAR, PM_NOREMOVE) != FALSE
                  && pending.wParam == 'q', "the unrelated translated character is pending before native offer");
    test.require (juce::detail::offerWindowsConfirmationMessageForTesting (window.hwnd(), WM_KEYUP, VK_RETURN,
                                                                         keyFlags (keypadEnter, false)),
                  "host-offer release took the existing translated-character early return");
    test.require (witness.ups == 0 && PeekMessageW (&pending, window.hwnd(), WM_CHAR, WM_CHAR, PM_NOREMOVE) == FALSE,
                  "early return drained the pending character before generic key-up delivery");
    SendMessageW (window.hwnd(), WM_CHAR, '\r', keyFlags (keypadEnter, true));
    test.saveFences();
    test.require (witness.returns == 1 && window.effects() == before && ! path.exists() && window.field->isShowing(),
                  "release custody alone never authorized the unrelated queued Return character");

    bool reentered = false;
    witness.onReturn = [&] {
        if (reentered) return;
        reentered = true;
        SendMessageW (window.hwnd(), WM_CHAR, '\r', keyFlags (keypadEnter, true));
    };
    test.require (juce::detail::offerWindowsConfirmationMessageForTesting (window.hwnd(), WM_KEYDOWN, VK_RETURN,
                                                                         keyFlags (keypadEnter, true)),
                  "actual host-offer down handled the originally admitted Return");
    window.send (keypadEnter, true); // Same physical key before its matching release.
    window.send (keypadEnter, false);
    window.awaitSave (path, before);
    test.require (reentered && witness.returns >= 4 && window.effects() == Window::oneSave (before),
                  "nested and duplicate delivery each arrived without a second Save");
}

void unknownOpeningCustody (Window& window, bool reopen)
{
    auto& test = window.test;
    // No raw Return has been admitted in this native focus episode. The
    // logical opening sample can represent either or both physical holds.
    SetFocus (nullptr);
    test.require (GetFocus() != window.hwnd() && window.focus(), "reestablished owned native focus before unknown opening");
    const juce::String name = reopen ? "Windows explicit reopen" : "Windows unknown pair";
    const auto path = window.file (name);
    {
        const juce::detail::ScopedWindowsConfirmationAsyncSample unknownHeld (true);
        window.openDialog (name);
    }
    KeyWitness witness (*window.field);
    const auto before = window.effects();
    window.send (mainReturn, false);
    window.send (mainReturn, true);
    window.send (mainReturn, false);
    test.saveFences();
    test.require (witness.returns > 0 && witness.ups == 2 && window.effects() == before
                  && ! path.exists() && window.field->isShowing(),
                  "one unknown release could not discharge the other possible physical hold");

    if (reopen)
    {
        SendMessageW (window.hwnd(), WM_KEYDOWN, VK_ESCAPE, keyFlags (0, true, false, 0x01));
        test.saveFences();
        test.require (! window.field->isShowing() && window.effects() == before && ! path.exists(),
                      "Escape dismissed unresolved startup state without saving");
        const juce::detail::ScopedWindowsConfirmationAsyncSample nowUp (false);
        window.openDialog (name);
    }
    else
    {
        window.send (keypadEnter, false);
        test.require (witness.ups == 3, "actual keypad release discharged the remaining possible physical hold");
    }

    window.send (mainReturn, true);
    window.send (mainReturn, false);
    window.awaitSave (path, before);
}

void focusAndLifetime (Window& window)
{
    auto& test = window.test;
    const auto path = window.file ("Windows focus and lifetime");
    window.send (mainReturn, true);
    window.openDialog ("Windows focus and lifetime");
    const auto before = window.effects();
    SetFocus (nullptr);
    test.require (GetFocus() != window.hwnd() && window.focus(), "lost and restored real owned HWND focus");
    window.field->grabKeyboardFocus();
    test.require (test.pumpUntil ([&] { return window.field->hasKeyboardFocus (false); }), "actual Save field regained focus");
    KeyWitness witness (*window.field);
    window.send (mainReturn, true, true);
    test.saveFences();
    test.require (witness.returns > 0 && window.effects() == before && ! path.exists(),
                  "focus change did not clear the held-key barrier");
    window.send (mainReturn, false);

    bool destroyed = false;
    witness.onReturn = [&] { destroyed = true; window.close(); };
    window.send (mainReturn, true);
    test.saveFences();
    test.require (destroyed && window.effects() == before && ! path.exists(),
                  "destroying the opt-in peer during original dispatch retired the offer");
    test.require (window.open(), "replacement HWND focus after teardown");
    window.openDialog ("Windows focus and lifetime");
    const auto reopened = window.effects();
    window.send (mainReturn, false);
    window.send (mainReturn, true);
    window.send (mainReturn, false);
    window.awaitSave (path, reopened);
}
#if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
 #include "editor_windows_custody_tests.h"
#endif
} // namespace
#endif

int runEditorWindowsReturnKeyTests()
{
   #if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION) && defined (ANAMORPH_WINDOWS_CONFIRMATION_TEST)
    Fixture test;
    try
    {
        const auto ownedWindow = std::make_unique<Window> (test);
        auto& window = *ownedWindow;
        if (! window.open()) return 77; // No native input scenario has run.
        queuedRelease (window, mainReturn, keypadEnter, "Windows main opener z");
        queuedRelease (window, keypadEnter, mainReturn, "Windows keypad opener z");
        hostOfferAndReentry (window);
        unknownOpeningCustody (window, false);
        unknownOpeningCustody (window, true);
        focusAndLifetime (window);
        std::printf ("%d checks, 0 failures in test-owned Win32 replay; constructed messages, 48 kHz/128, no audio device\n",
                     test.checks);
        return 0;
    }
    catch (const std::exception& error)
    {
        std::fprintf (stderr, "Win32 Save replay failed at check %d: %s\n", test.checks, error.what());
        return 1;
    }
   #else
    std::fprintf (stderr, "Win32 Save replay requires the prepared Windows overlay and test-only controls\n");
    return 2;
   #endif
}

int runEditorWindowsCustodyTests (const char* route, const char* physicalKey)
{
   #if defined (JUCE_ANAMORPH_WINDOWS_CONFIRMATION_TRACE)
    const auto wndproc = std::strcmp (route, "wndproc") == 0;
    const auto hookFocus = std::strcmp (route, "hook-focus") == 0;
    const auto hookOther = std::strcmp (route, "hook-other") == 0;
    const auto hookSame = std::strcmp (route, "hook-same") == 0;
    const auto hookFilter = std::strcmp (route, "hook-filter") == 0;
    const auto hookFilterFlags = std::strcmp (route, "hook-filter-flags") == 0;
    const auto wndOverlap = std::strcmp (route, "wnd-overlap") == 0;
    const auto hookOverlap = std::strcmp (route, "hook-overlap") == 0;
    const auto useHook = ! wndproc && ! wndOverlap;
    const auto mainKey = std::strcmp (physicalKey, "main") == 0;
    if ((! wndproc && ! hookFocus && ! hookOther && ! hookSame && ! hookFilter && ! hookFilterFlags && ! wndOverlap && ! hookOverlap)
        || (! mainKey && std::strcmp (physicalKey, "keypad") != 0))
    {
        std::fprintf (stderr, "Unknown Windows custody route or physical key\n");
        return 2;
    }

    const auto dispatch = wndOverlap ? Fixture::Dispatch::juceSystemPump
                                     : (useHook ? Fixture::Dispatch::hostPump : Fixture::Dispatch::jucePump);
    Fixture test (dispatch);
    bool cleanupBlocked = false;
    try
    {
        const auto trace = std::make_unique<WindowsCustodyTrace> (test);
        std::optional<juce::detail::WindowsHooks> hook;
        if (useHook) hook.emplace();
        const auto a = std::make_unique<Window> (test);
        const auto b = std::make_unique<Window> (test);
        if (! a->open() || ! b->open()) return 77;
        for (const auto key : std::array<int, 5> { VK_RETURN, VK_MENU, VK_CONTROL, VK_SHIFT, VK_SPACE })
            test.require ((GetAsyncKeyState (key) & 0x8000) == 0, "physical keys initially up on the owned test desktop");
        TestInputStream input (*a, *trace, cleanupBlocked);
        const auto identity = mainKey ? mainReturn : keypadEnter;
        if (wndproc || hookFocus)
            focusRetarget (*trace, input, *a, *b, identity, hookFocus);
        if (hookOther || hookSame)
            deferredHookForward (*trace, input, *a, *b, identity, hookSame);
        if (wndproc || hookFilter)
            filteredFirstRemoval (*trace, input, *a, *b, identity, hookFilter);
        if (hookFilterFlags)
            filteredFirstRemoval (*trace, input, *a, *b, identity, true, PM_REMOVE | PM_QS_INPUT);
        if (wndOverlap || hookOverlap)
        {
            ordinaryOverlap (*trace, input, *a, identity);
            sameTickRearm (*trace, input, *a, identity);
            checkReplacementKeys (*trace, input, *a, identity, false);
            checkSpaceOpener (*trace, input, *a, identity);
            checkReplacementKeys (*trace, input, *a, identity, true);
        }
        test.require (input.held == 0 && ! trace->overflow, "native trace finished with no injected held keys or discarded rows");
        std::printf ("%d checks, 0 failures in the owned Windows custody regression\n", test.checks);
        std::printf ("Windows custody trace complete: route=%s key=%s\n", route, physicalKey);
        return 0;
    }
    catch (const std::exception& error)
    {
        std::fprintf (stderr, "Windows custody trace failed: route=%s key=%s check=%d: %s\n",
                      route, physicalKey, test.checks, error.what());
        return cleanupBlocked ? 76 : 1;
    }
   #else
    (void) route;
    (void) physicalKey;
    std::fprintf (stderr, "Windows custody trace requires the prepared Windows overlay and test-only controls\n");
    return 2;
   #endif
}
