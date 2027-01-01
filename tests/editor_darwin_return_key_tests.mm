// Test-owned AppKit windows and direct view dispatch. No event is posted to
// the system event stream. The replay scope supplies the controlled source
// prerequisite for constructed NSEvents in this nonshipping target only.
#include "PluginEditor.h"
#include "preset_choice_fixture.h"
#include "appkit_pump_trace.h"
#import <AppKit/AppKit.h>
#include <Carbon/Carbon.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <functional>
#include <memory>
#include <pthread.h>
#include <stdexcept>
#include <tuple>
#include <vector>

namespace
{
constexpr unsigned short mainReturn = kVK_Return;
constexpr unsigned short keypadEnter = kVK_ANSI_KeypadEnter;
static_assert (mainReturn == 0x24 && keypadEnter == 0x4c && kVK_Space == 0x31);

enum class Delivery { key, equivalentThenKey, imeThenFallback };

using appkit_pump_trace::Point;
using appkit_pump_trace::Trace;

std::uint64_t threadId() noexcept
{
    std::uint64_t id = 0;
    return pthread_threadid_np (nullptr, &id) == 0 ? id : 0;
}

std::shared_ptr<Trace> openPumpTrace()
{
    const auto* path = std::getenv ("ANAMORPH_APPKIT_PUMP_TRACE");
    if (path == nullptr || *path == 0) return {};
    try { return std::make_shared<Trace> (path); }
    catch (const std::exception& error)
    {
        std::fprintf (stderr, "AppKit pump observation unavailable: %s\n", error.what());
        return {};
    }
}

template<class T, class Match>
T* findComponent (juce::Component& root, Match match)
{
    if (auto* component = dynamic_cast<T*> (&root); component != nullptr && match (*component))
        return component;
    for (auto* child : root.getChildren())
        if (auto* component = findComponent<T> (*child, match)) return component;
    return nullptr;
}

struct Fixture
{
    int checks = 0;
    NSTimeInterval lastTimestamp = 0.0;
    std::shared_ptr<Trace> textTrace;

    void require (bool condition, const char* observation)
    {
        ++checks;
        if (! condition) throw std::runtime_error (observation);
    }

    template<class Predicate>
    void waitFor (Predicate ready, const char* observation, Trace* trace = nullptr)
    {
        appkit_pump_trace::PumpObserver observer (trace);
        const auto deadline = juce::Time::getMillisecondCounterHiRes() + 3000.0;
        if (trace != nullptr) trace->mark (Point::waitBegin, threadId());
        while (! ready() && juce::Time::getMillisecondCounterHiRes() < deadline)
        {
            @autoreleasepool
            {
                observer.begin();
                const auto drained = CFRunLoopRunInMode (kCFRunLoopDefaultMode, 0.01, true);
                observer.end (drained);

                if (trace != nullptr) trace->mark (Point::dequeueBegin);
                auto* event = [NSApp nextEventMatchingMask: NSEventMaskAny
                                                  untilDate: NSDate.distantPast
                                                     inMode: NSDefaultRunLoopMode dequeue: YES];
                if (trace != nullptr) trace->mark (Point::dequeueEnd, event != nil);
                if (event != nil)
                {
                    if (trace != nullptr) trace->mark (Point::sendBegin);
                    [NSApp sendEvent: event];
                    if (trace != nullptr) trace->mark (Point::sendEnd);
                }
            }
        }
        const auto completed = ready();
        if (trace != nullptr) trace->mark (Point::waitResult, completed);
        require (completed, observation);
    }

    void saveFence()
    {
        // The TextEditor Return command posts the Save button command. Cross
        // both message boundaries even when no command should have been posted.
        struct Fence { bool postedSecond = false, complete = false; };
        auto fence = std::make_shared<Fence>();
        require (juce::MessageManager::callAsync ([fence] {
            fence->postedSecond = juce::MessageManager::callAsync ([fence] { fence->complete = true; });
            if (! fence->postedSecond) fence->complete = true;
        }), "first Save queue boundary was posted");
        waitFor ([&] { return fence->complete; }, "both posted Save commands crossed the queue");
        require (fence->postedSecond, "second Save queue boundary was posted");
    }

    NSTimeInterval timestamp()
    {
        return lastTimestamp = std::max (NSProcessInfo.processInfo.systemUptime, lastTimestamp + 0.000001);
    }

    NSEvent* keyEvent (NSView* view, unsigned short key, bool down, bool repeat = false,
                       NSEventModifierFlags modifiers = 0)
    {
        NSString* characters = key == keypadEnter ? @"\003" : (key == mainReturn ? @"\r" : @"\033");
        if (key == kVK_Space) characters = @" ";
        if (key == keypadEnter) modifiers |= NSEventModifierFlagNumericPad;
        auto* event = [NSEvent keyEventWithType: (down ? NSEventTypeKeyDown : NSEventTypeKeyUp)
                                     location: NSZeroPoint modifierFlags: modifiers timestamp: timestamp()
                                 windowNumber: view.window.windowNumber context: nil characters: characters
                  charactersIgnoringModifiers: characters isARepeat: repeat keyCode: key];
        require (event != nil && event.keyCode == key && event.window == view.window
                 && event.type == (down ? NSEventTypeKeyDown : NSEventTypeKeyUp)
                 && (! down || event.isARepeat == repeat),
                 "AppKit event carries the expected physical key code, repeat and test window");
        return event;
    }

    void dispatch (NSView* view, NSEvent* event, bool replay, Delivery delivery = Delivery::key)
    {
        require (view.window != nil && view.window.windowNumber == event.windowNumber,
                 "replay is addressed to its own test view");
        const auto down = event.type == NSEventTypeKeyDown;
        std::printf ("Darwin AppKit replay: key=0x%02x down=%d repeat=%d controlled-source=%d route=%d\n",
                     static_cast<unsigned> (event.keyCode), down, down && event.isARepeat,
                     replay, static_cast<int> (delivery));
        const auto send = [&] {
            if (event.type == NSEventTypeKeyUp)
                [view keyUp: event];
            else
            {
                if (delivery == Delivery::equivalentThenKey)
                    (void) [view performKeyEquivalent: event];
                [view keyDown: event];
            }
        };
        if (replay)
        {
           #if defined (JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION) && ANAMORPH_DARWIN_CONFIRMATION_TEST
            const juce::detail::ScopedDarwinConfirmationReplay scope (event, delivery == Delivery::imeThenFallback);
            send();
           #else
            throw std::runtime_error ("protected AppKit replay requires the prepared Darwin overlay");
           #endif
        }
        else
            send();
    }
};

struct KeyWitness final : juce::KeyListener
{
    int returns = 0, fresh = 0, releases = 0;
    bool consume = false;
    std::function<void (const juce::KeyPress&)> duringReturn;

    bool keyPressed (const juce::KeyPress& key, juce::Component*) override
    {
        if (! key.isKeyCode (juce::KeyPress::returnKey)) return false;
        ++returns;
       #if defined (JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION) && ANAMORPH_DARWIN_CONFIRMATION_TEST
        if (key.getDarwinConfirmationForTesting() == juce::KeyPress::DarwinConfirmation::fresh)
            ++fresh;
       #endif
        if (duringReturn) duringReturn (key);
        return consume;
    }

    bool keyStateChanged (bool down, juce::Component*) override
    {
        if (! down) ++releases;
        return false;
    }
};

struct Listen
{
    juce::Component::SafePointer<juce::Component> target;
    KeyWitness& witness;
    Listen (juce::Component& component, KeyWitness& observer) : target (&component), witness (observer)
    {
        component.addKeyListener (&witness);
    }
    ~Listen() { if (target != nullptr) target->removeKeyListener (&witness); }
};

struct Window
{
    Fixture& fixture;
    AnamorphAudioProcessor processor;
    std::unique_ptr<juce::DocumentWindow> window;
    std::unique_ptr<juce::AudioProcessorEditor> attachedEditor;
    juce::TextEditor* nameField = nullptr;
    juce::Button* saveButton = nullptr;
    int returnCallbacks = 0, saveCallbacks = 0, captures = 0, saved = 0, metadata = 0;

    explicit Window (Fixture& test) : fixture (test)
    {
        processor.prepareToPlay (48000.0, 128);
        auto& presets = processor.getPresets();
        presets.beforeStateCapture = [this, previous = presets.beforeStateCapture] {
            ++captures;
            if (previous) previous();
        };
        presets.onSaved = [this, previous = presets.onSaved] {
            ++saved;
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

    AnamorphAudioProcessorEditor* installedEditor() const
    {
        auto* content = window != nullptr ? window->getContentComponent() : attachedEditor.get();
        return static_cast<AnamorphAudioProcessorEditor*> (content);
    }

    AnamorphAudioProcessorEditor& editor() const { return *installedEditor(); }

    NSView* view() const
    {
        auto* peer = editor().getPeer();
        return peer == nullptr ? nil : static_cast<NSView*> (peer->getNativeHandle());
    }

    void open (NSView* parent = nil)
    {
        if (parent != nil)
        {
            attachedEditor.reset (processor.createEditor());
            attachedEditor->addToDesktop (0, parent);
            attachedEditor->setVisible (true);
        }
        else
        {
            window = std::make_unique<juce::DocumentWindow> ("Anamorph AppKit Save regression", juce::Colours::black, 0);
            window->setUsingNativeTitleBar (true);
            window->setContentOwned (processor.createEditor(), true);
            window->centreWithSize (window->getWidth(), window->getHeight());
            window->setVisible (true);
        }
        focus();
        saveButton = findComponent<juce::Button> (editor(), [] (const auto& b) { return b.getButtonText() == "Save"; });
        fixture.require (saveButton != nullptr && saveButton->getParentComponent() != nullptr,
                         "product Save button exists");
        nameField = findComponent<juce::TextEditor> (*saveButton->getParentComponent(), [] (const auto&) { return true; });
        fixture.require (nameField != nullptr && nameField->onReturnKey != nullptr && saveButton->onClick != nullptr,
                         "product TextEditor Return and Save callbacks exist");
        nameField->onReturnKey = [this, previous = nameField->onReturnKey] { ++returnCallbacks; previous(); };
        saveButton->onClick = [this, previous = saveButton->onClick] { ++saveCallbacks; previous(); };
    }

    void close()
    {
        if (window == nullptr && attachedEditor == nullptr) return;
        if (auto* installed = installedEditor())
            processor.editorBeingDeleted (installed);
        if (attachedEditor != nullptr)
        {
            attachedEditor->removeFromDesktop();
            attachedEditor.reset();
        }
        else
        {
            window->clearContentComponent();
            window.reset();
        }
        nameField = nullptr;
        saveButton = nullptr;
    }

    void focus()
    {
        if (window != nullptr) window->toFront (true);
        fixture.require (view() != nil && view().window != nil, "test window owns a live AppKit NSView peer");
        auto* nativeView = view();
        auto* nativeWindow = nativeView.window;
        if (! NSApp.isActive) juce::Process::makeForegroundProcess();
        [nativeWindow makeKeyAndOrderFront: nil];
        fixture.require ([nativeWindow makeFirstResponder: nativeView], "test view accepted first responder");
        auto nextRequest = juce::Time::getMillisecondCounterHiRes() + 80.0;
        const auto hasNativeFocus = [&] {
            return NSApp.isActive && NSApp.keyWindow == nativeWindow && nativeWindow.isKeyWindow
                && nativeWindow.firstResponder == nativeView;
        };
        try
        {
            // AppKit activation can arrive after the first order request.
            // Reissue the request for this test-owned window while pumping
            // the application's real event and message queues.
            fixture.waitFor ([&] {
                if (hasNativeFocus()) return true;
                const auto now = juce::Time::getMillisecondCounterHiRes();
                if (now >= nextRequest)
                {
                    if (! NSApp.isActive) juce::Process::makeForegroundProcess();
                    [nativeWindow makeKeyAndOrderFront: nil];
                    if (nativeWindow.firstResponder != nativeView)
                        (void) [nativeWindow makeFirstResponder: nativeView];
                    nextRequest = now + 80.0;
                }
                return false;
            }, "test view owns native key-window focus");
        }
        catch (...)
        {
            std::fprintf (stderr, "AppKit focus: running=%d active=%d canBecomeKey=%d visible=%d key=%d appKey=%d responder=%d\n",
                          NSApp.isRunning, NSApp.isActive, nativeWindow.canBecomeKeyWindow, nativeWindow.isVisible,
                          nativeWindow.isKeyWindow, NSApp.keyWindow == nativeWindow, nativeWindow.firstResponder == nativeView);
            throw;
        }
    }

    void openDialog()
    {
        // This is the same production callback the Save Preset menu item calls.
        editor().showSavePreset (true);
        fixture.waitFor ([&] { return nameField->isShowing() && nameField->hasKeyboardFocus (false); },
                         "actual Save field gained JUCE focus inside its AppKit peer");
    }

    void editWidth (float value)
    {
        auto* parameter = processor.getAPVTS().getParameter (pid::width);
        parameter->beginChangeGesture();
        parameter->setValueNotifyingHost (value);
        parameter->endChangeGesture();
        processor.pollUndoCoalesce();
    }

    float width()
    {
        return processor.getAPVTS().getParameter (pid::width)->getValue();
    }

    auto effects() const { return std::tuple { returnCallbacks, saveCallbacks, captures, saved, metadata }; }

    auto state()
    {
        std::vector<float> parameters;
        for (const auto* parameter : processor.getParameters()) parameters.push_back (parameter->getValue());
        return std::tuple { std::move (parameters), processor.abActiveSlot(), processor.canUndo(), processor.canRedo(),
                            processor.getInternal().generation(), processor.getPresets().currentName() };
    }
};

juce::File presetFile (const juce::String& name)
{
    return anamorph::PresetManager::presetDirectory().getChildFile (name + ".anamorph");
}

juce::MemoryBlock bytes (Fixture& test, const juce::File& file)
{
    juce::MemoryBlock contents;
    test.require (file.loadFileAsData (contents) && ! contents.isEmpty(), "observed the existing preset bytes");
    return contents;
}

void editExisting (Fixture& test, Window& window, const juce::String& name)
{
    window.editWidth (0.25f);
    test.require (window.processor.getPresets().saveUser (name) == anamorph::PresetManager::OpResult::completed,
                  "seeded the existing named preset through the actual writer");
    window.editWidth (0.75f);
    test.require (window.processor.getPresets().isDirty(), "parameter edit distinguishes a rejected overwrite from the seed");
}

void down (Fixture& test, Window& window, unsigned short key, bool repeat = false,
           Delivery delivery = Delivery::key, bool replay = true)
{
    test.dispatch (window.view(), test.keyEvent (window.view(), key, true, repeat), replay, delivery);
}

void up (Fixture& test, Window& window, unsigned short key, bool replay = true)
{
    test.dispatch (window.view(), test.keyEvent (window.view(), key, false), replay);
}

void closeWithEscape (Fixture& test, Window& window)
{
    down (test, window, 0x35, false, Delivery::key, false);
    up (test, window, 0x35, false);
    test.saveFence();
    test.require (! window.nameField->isShowing(), "AppKit Escape closed the existing product dialog");
}

void mouseSave (Fixture& test, Window& window, const juce::File& destination)
{
    struct HitWitness final : juce::MouseListener
    {
        explicit HitWitness (juce::Button& button) : target (&button) { button.addMouseListener (this, false); }
        ~HitWitness() override { if (target != nullptr) target->removeMouseListener (this); }
        void mouseDown (const juce::MouseEvent& e) override { if (e.originalComponent == target.getComponent()) ++downs; }
        void mouseUp (const juce::MouseEvent& e) override { if (e.originalComponent == target.getComponent()) ++ups; }

        juce::Component::SafePointer<juce::Button> target;
        int downs = 0, ups = 0;
    } hits (*window.saveButton);

    auto* view = window.view();
    auto* nativeWindow = view.window;
    const auto centre = window.window->getLocalPoint (window.saveButton, window.saveButton->getLocalBounds().getCentre());
    const auto point = [view convertPoint: NSMakePoint (centre.x, centre.y) toView: nil];
    const auto intendedHit = window.window->getComponentAt (centre) == window.saveButton;
    const auto nativeHit = [&] { return view.window == nativeWindow && window.window->contains (centre); };
    const auto event = [&] (NSEventType type) {
        return [NSEvent mouseEventWithType: type location: point modifierFlags: 0 timestamp: test.timestamp()
                              windowNumber: nativeWindow.windowNumber context: nil eventNumber: 1 clickCount: 1 pressure: 1.0f];
    };
    const auto before = window.effects();
    const auto nativeDowns = juce::Desktop::getInstance().getMouseButtonClickCounter();
    const auto report = [&] {
        const auto [oldReturns, oldClicks, oldCaptures, oldSaves, oldMetadata] = before;
        const auto [returns, clicks, captures, saves, metadata] = window.effects();
        const auto screenPoint = [nativeWindow convertPointToScreen: point];
        const auto topWindow = [NSWindow windowNumberAtPoint: screenPoint belowWindowWithWindowNumber: 0];
        std::printf ("AppKit mouse routing: native-hit=%d key=%d responder=%d window=%ld top-window=%ld native-downs=%d\n",
                     nativeHit(), nativeWindow.isKeyWindow, nativeWindow.firstResponder == view,
                     static_cast<long> (nativeWindow.windowNumber), static_cast<long> (topWindow),
                     juce::Desktop::getInstance().getMouseButtonClickCounter() - nativeDowns);
        std::printf ("AppKit mouse: geometry-hit=%d view=(%.2f,%.2f) downs=%d ups=%d button-down=%d returns=%d clicks=%d captures=%d saves=%d metadata=%d file=%d dialog=%d\n",
                     intendedHit, point.x, point.y, hits.downs, hits.ups, window.saveButton->isDown(),
                     returns - oldReturns, clicks - oldClicks,
                     captures - oldCaptures, saves - oldSaves, metadata - oldMetadata, destination.existsAsFile(),
                     window.nameField->isShowing());
    };

    try
    {
        test.require (nativeWindow != nil && intendedHit && window.saveButton->isShowing() && window.saveButton->isEnabled(),
                      "the chosen AppKit mouse point targets the visible, enabled Save button");
        // MouseInputSource also checks the desktop peer's native hit route.
        // Let AppKit finish ordering this test-owned window before replay.
        [nativeWindow orderFrontRegardless];
        test.waitFor (nativeHit, "the test window owns the native hit at the Save button");
        auto* press = event (NSEventTypeLeftMouseDown);
        if (press == nil) throw std::runtime_error ("AppKit could not construct the test mouse press");
        // In this console and in a host, JUCE queues these selectors on Cocoa's main thread.
        // A fence on JUCE's message source cannot witness their delivery.
        [view mouseDown: press];
        test.waitFor ([&] { return hits.downs != 0; }, "native mouse press reached the actual Save button");
        test.require (hits.downs == 1 && window.saveButton->isDown() && window.effects() == before && ! destination.exists(),
                      "native mouse press put the intended button down without completing Save");
        auto* release = event (NSEventTypeLeftMouseUp);
        if (release == nil) throw std::runtime_error ("AppKit could not construct the test mouse release");
        [view mouseUp: release];
        test.waitFor ([&] { return hits.ups != 0; }, "native mouse release reached the actual Save button");
        test.saveFence();
        test.require (hits.downs == 1 && hits.ups == 1, "one native press and release reached the intended button");
    }
    catch (...)
    {
        report();
        throw;
    }
    report();
}

void overlap (Fixture& test, unsigned short opener, unsigned short other, bool delayed)
{
    Window window (test);
    const juce::String name = opener == mainReturn ? "Darwin Return replay z" : "Darwin keypad replay z";
    editExisting (test, window, name);
    const auto file = presetFile (name);
    const auto baseline = bytes (test, file);
    window.open();
    window.editor().grabKeyboardFocus();
    auto* focused = juce::Component::getCurrentlyFocusedComponent();
    test.require (focused != nullptr && (focused == &window.editor() || window.editor().isParentOf (focused)),
                  "the opener is delivered inside the product editor");
    {
        KeyWitness opening;
        opening.consume = true;
        const Listen observe (*focused, opening);
        down (test, window, opener);
        if (delayed) down (test, window, other);
        test.require (opening.returns == (delayed ? 2 : 1), "original opening press and pre-focus events reached the peer");
    }
    test.saveFence();
    window.openDialog();
    test.require (window.nameField->getText() == name, "Save starts with the actual existing preset name");
    KeyWitness witness;
    const Listen observe (*window.nameField, witness);
    const auto effects = window.effects();
    const auto state = window.state();
    const auto width = window.width();
    const auto presetCount = [&] {
        return file.getParentDirectory().findChildFiles (juce::File::findFiles, false, "*.anamorph").size();
    };
    const auto originalCount = presetCount();
    const auto noSave = [&] (const char* condition) {
        test.saveFence();
        test.require (window.effects() == effects && window.state() == state && window.width() == width
                      && bytes (test, file) == baseline && presetCount() == originalCount && window.nameField->isShowing()
                      && window.nameField->hasKeyboardFocus (false), condition);
    };
    const auto rejected = [&] (unsigned short key, bool repeat, Delivery route) {
        const int previous = witness.returns;
        const int fresh = witness.fresh;
        auto* event = test.keyEvent (window.view(), key, true, repeat);
        test.dispatch (window.view(), event, true, route);
        test.require (witness.returns > previous && witness.fresh == fresh,
                      "rejected original reached Save's focused dispatch without fresh authority");
        noSave ("rejected event left callbacks, write attempts, metadata, bytes, focus and state unchanged");
        return event;
    };
    // The second ordinary down joins the already held opening key. In the
    // delayed-focus variant it arrived before the Save field was even shown.
    rejected (opener, true, Delivery::key);
    auto* oldOther = rejected (other, delayed, Delivery::equivalentThenKey);
    up (test, window, opener);
    test.require (witness.releases == 1, "opener's actual peer key-up reached the Save field");
    rejected (other, true, Delivery::imeThenFallback);

    const auto beforeSyntheticUp = witness.releases;
    auto* commandRepeat = test.keyEvent (window.view(), other, true, true, NSEventModifierFlagCommand);
    test.dispatch (window.view(), commandRepeat, true);
    test.require (witness.releases > beforeSyntheticUp, "pinned AppKit command path delivered its synthetic logical key-up");
    noSave ("command repeat and its synthetic key-up left the dialog intact");
    rejected (opener, false, Delivery::key);
    up (test, window, opener);

    // A constructed up with no replay source token can reach ordinary JUCE
    // state handling. The matching physical entry still blocks confirmation.
    up (test, window, other, false);
    rejected (opener, false, Delivery::key);
    up (test, window, opener);
    rejected (other, true, Delivery::key);
    up (test, window, other);

    const int oldFresh = witness.fresh;
    test.dispatch (window.view(), oldOther, true);
    test.require (witness.fresh == oldFresh, "a previously rejected original stays ineligible after interleaved events and releases");
    noSave ("replayed original could not overwrite the preset");
    rejected (opener, true, Delivery::key);
    up (test, window, opener);
    down (test, window, opener, false, Delivery::key, false);
    noSave ("unproved constructed AppKit down cannot Save after the genuine release sequence");
    (void) window.nameField->keyPressed (juce::KeyPress (juce::KeyPress::returnKey));
    noSave ("an unbound constructed JUCE KeyPress cannot Save");

    // Queue text and confirmation separately. The first action enters the
    // actual NSView text-input client. That edit belongs to the saved name.
    window.nameField->setText (name.dropLastCharacters (1));
    window.nameField->moveCaretToEnd();
    auto* view = window.view();
    auto* later = test.keyEvent (view, other, true);
    const auto previousDeliveries = witness.returns;
    bool nested = false;
    int nestedDeliveries = 0;
    witness.duringReturn = [&] (const juce::KeyPress& key) {
        if (nested || witness.fresh != oldFresh + 1) return;
        nested = true;
        const juce::KeyPress copy (key);
        (void) window.nameField->keyPressed (copy);
        const auto beforeNested = witness.returns;
        down (test, window, other, true);
        nestedDeliveries = witness.returns - beforeNested;
    };
    const juce::Component::SafePointer<juce::Component> guard (window.window.get());
    test.require (juce::MessageManager::callAsync ([guard, view] {
        if (guard != nullptr) [(id<NSTextInputClient>) view insertText: @"z" replacementRange: NSMakeRange (NSNotFound, 0)];
    }), "queued AppKit text ahead of fresh confirmation");
    // This lambda captures the live fixture through the window guard. Cleanup
    // destroys the guard's window before the fixture goes out of scope.
    struct PostedDispatch { bool delivered = false; std::exception_ptr error; };
    auto posted = std::make_shared<PostedDispatch>();
    test.require (juce::MessageManager::callAsync ([guard, view, later, &test, posted] {
        if (guard != nullptr)
            try { test.dispatch (view, later, true, Delivery::imeThenFallback); }
            catch (...) { posted->error = std::current_exception(); }
        posted->delivered = true;
    }), "queued the actual native focused confirmation after text");
    test.waitFor ([&] { return posted->delivered; }, "queued text and native replay were delivered before the Save fence");
    if (posted->error) std::rethrow_exception (posted->error);
    test.saveFence();
    test.require (nested && nestedDeliveries > 0 && witness.returns == previousDeliveries + nestedDeliveries + 2
                  && witness.fresh == oldFresh + 1,
                  "one original event granted one fresh opportunity across IME, nested dispatch and fallback");
    const auto [returned, clicked, captured, written, published] = effects;
    test.require (window.effects() == std::tuple { returned + 1, clicked + 1, captured, written, published }
                  && bytes (test, file) == baseline, "the fresh press opened a question without writing");
    presetChoice::confirm (test, *window.nameField, name);
    test.saveFence();
    test.require (window.effects() == std::tuple { returned + 1, clicked + 1, captured + 1, written + 1, published + 1 }
                  && ! window.nameField->isShowing() && window.processor.getPresets().currentName() == name,
                  "one later fresh event saved the exact queued name and published metadata once");
    test.require (bytes (test, file) != baseline, "the fresh confirmation changed the existing preset file");
    up (test, window, other);
    test.saveFence();
    test.require (window.effects() == std::tuple { returned + 1, clicked + 1, captured + 1, written + 1, published + 1 },
                  "release after the accepted Save left no rejected command pending");
    window.editWidth (0.125f);
    test.require (window.processor.getPresets().loadFile (file) == anamorph::PresetManager::OpResult::completed
                  && window.width() == width,
                  "the actual preset reopens with the exact edited Width");
}

void sameWindowEquivalentRouting (Fixture& test)
{
    const auto closeHost = [] (NSWindow* host) {
        [host close];
        [host release];
    };
    const std::unique_ptr<NSWindow, decltype (closeHost)> host (
        [[NSWindow alloc] initWithContentRect: NSMakeRect (80, 80, 1100, 720)
                                   styleMask: NSWindowStyleMaskTitled
                                     backing: NSBackingStoreBuffered defer: NO], closeHost);
    [host.get() setReleasedWhenClosed: NO];
    auto* parent = [host.get() contentView];
    test.require (parent != nil, "the test host owns one native window and a content view");

    Window first (test), second (test);
    first.open (parent);
    second.open (parent);

    const auto run = [&] (Window& unrelated, Window& receiver, unsigned short key, const juce::String& name) {
        receiver.focus();
        // The embedded peer also maintains JUCE focus separately from AppKit's
        // first responder. Establish both via the real peer before opening.
        receiver.editor().getPeer()->grabFocus();
        editExisting (test, receiver, name);
        receiver.openDialog();
        const auto file = presetFile (name);
        auto* a = unrelated.view();
        auto* b = receiver.view();
        test.require (a != nil && b != nil && a != b && a.window == host.get() && b.window == host.get()
                      && unrelated.editor().getPeer() != receiver.editor().getPeer(),
                      "two distinct live JUCE peers occupy the same native window");
        test.require (host.get().isKeyWindow && host.get().firstResponder == b
                      && receiver.editor().getPeer()->isFocused()
                      && juce::Component::getCurrentlyFocusedComponent() == receiver.nameField
                      && receiver.nameField->getPeer() == receiver.editor().getPeer()
                      && receiver.nameField->hasKeyboardFocus (false),
                      "the second peer owns both native first-responder and Save field focus");

        KeyWitness witness;
        const Listen listen (*receiver.nameField, witness);
        const auto unrelatedEffects = unrelated.effects();
        const auto unrelatedState = unrelated.state();
        const auto traverse = [&] (NSEvent* event) {
            const auto before = witness.returns;
            const auto earlyHandled = [a performKeyEquivalent: event];
            std::printf ("AppKit same-window equivalent: key=0x%02x A-handled=%d deliveries-from-A=%d\n",
                         static_cast<unsigned> (event.keyCode), earlyHandled, witness.returns - before);
            test.require (! earlyHandled && witness.returns == before,
                          "the unrelated equivalent peer declined before delivering to the focused Save field");
            // Model AppKit's traversal explicitly with one event object. A
            // handled answer from the earlier view must prevent this offer.
            test.require ([b performKeyEquivalent: event], "the actual receiver handled its native equivalent");
            test.require (witness.returns == before + 1, "the identical original reached the Save field once at its receiver");
        };
        const auto route = [&] (NSEvent* event, bool proven) {
            if (proven)
            {
               #if defined (JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION) && ANAMORPH_DARWIN_CONFIRMATION_TEST
                const juce::detail::ScopedDarwinConfirmationReplay source (event);
                traverse (event);
               #else
                throw std::runtime_error ("same-window AppKit replay requires the prepared Darwin overlay");
               #endif
            }
            else
                traverse (event);
        };

        const auto accept = [&] {
            const auto baseline = bytes (test, file);
            const auto previousFresh = witness.fresh;
            const auto [returned, clicked, captured, written, published] = receiver.effects();
            const auto oneSave = std::tuple { returned + 1, clicked + 1, captured + 1, written + 1, published + 1 };
            receiver.nameField->setText (name.dropLastCharacters (1));
            receiver.nameField->moveCaretToEnd();
            const juce::Component::SafePointer<juce::TextEditor> field (receiver.nameField);
            auto textDelivered = std::make_shared<bool> (false);
            const auto trace = test.textTrace;
            if (trace != nullptr)
            {
                trace->beginCase (key);
                trace->mark (Point::capturedView, b != nil);
                trace->mark (Point::postBegin, threadId());
            }
            const auto posted = juce::MessageManager::callAsync ([field, b, textDelivered, trace] {
                if (trace != nullptr)
                {
                    trace->mark (Point::callbackEntry);
                    trace->mark (Point::callbackThread, threadId());
                }
                const auto hasField = field != nullptr;
                if (trace != nullptr) trace->mark (Point::receiverGuard, hasField);
                if (hasField)
                {
                    if (trace != nullptr) trace->mark (Point::insertBegin);
                    [(id<NSTextInputClient>) b insertText: @"z" replacementRange: NSMakeRange (NSNotFound, 0)];
                    if (trace != nullptr) trace->mark (Point::insertEnd);
                }
                if (trace != nullptr) trace->mark (Point::publishBegin);
                *textDelivered = true;
                if (trace != nullptr) trace->mark (Point::publishEnd);
            });
            if (trace != nullptr) trace->mark (Point::postResult, posted);
            test.require (posted, "queued text for the actual same-window receiver");
            test.waitFor ([&] { return *textDelivered; }, "same-window text input reached its native receiver", trace.get());
            test.require (field != nullptr && field->getText() == name,
                          "native text input completed the name before confirmation");
            route (test.keyEvent (b, key, true), true);
            test.require (witness.fresh == previousFresh + 1,
                          "the same-window receiver observed exactly one fresh confirmation");
            test.saveFence();
            test.require (receiver.effects() == std::tuple { returned + 1, clicked + 1, captured, written, published }
                          && bytes (test, file) == baseline, "same-window Return requested replacement only");
            presetChoice::confirm (test, *receiver.nameField, name);
            test.saveFence();
            const auto saveCompleted = [&] { return field != nullptr && receiver.effects() == oneSave && ! field->isShowing(); };
            try
            {
                test.waitFor (saveCompleted, "one posted Return, click, capture, write and metadata update closed the dialog");
            }
            catch (...)
            {
                const auto [r, c, a, w, m] = receiver.effects();
                std::fprintf (stderr, "AppKit same-window Save: return=%d click=%d capture=%d write=%d metadata=%d showing=%d\n",
                              r - returned, c - clicked, a - captured, w - written, m - published,
                              field != nullptr && field->isShowing());
                throw;
            }
            test.require (receiver.processor.getPresets().currentName() == name,
                          "the same-window Save published the exact completed name");
            test.require (bytes (test, file) != baseline, "the fresh equivalent updated the existing preset bytes");
            up (test, receiver, key);
            test.saveFence();
            test.require (receiver.effects() == oneSave && unrelated.effects() == unrelatedEffects
                          && unrelated.state() == unrelatedState,
                          "neither peer retained a rejected Save command or changed unrelated state");
        };

        // With the traversal guard omitted, this fresh event stops at A
        // before the intended receiver has a chance to offer authority.
        accept();
        receiver.editWidth (0.5f);
        receiver.openDialog();
        const auto baseline = bytes (test, file);
        const auto savedWidth = receiver.width();
        const auto effects = receiver.effects();
        const auto state = receiver.state();
        const auto rejected = [&] (NSEvent* event, bool proven) {
            const auto previousFresh = witness.fresh;
            route (event, proven);
            test.saveFence();
            test.require (witness.fresh == previousFresh && receiver.effects() == effects
                          && receiver.state() == state && bytes (test, file) == baseline
                          && receiver.nameField->isShowing() && receiver.nameField->hasKeyboardFocus (false),
                          "the actual receiver rejected confirmation with no callback, write, metadata or state change");
        };

        const auto other = key == mainReturn ? keypadEnter : mainReturn;
        rejected (test.keyEvent (b, key, true), false);
        rejected (test.keyEvent (b, key, true, true), true);
        auto* original = test.keyEvent (b, other, true);
        rejected (original, true);
        up (test, receiver, key);
        rejected (test.keyEvent (b, other, true, true), true);
        up (test, receiver, other);
        rejected (original, true);

        accept();
        receiver.editWidth (0.125f);
        test.require (receiver.processor.getPresets().loadFile (file) == anamorph::PresetManager::OpResult::completed
                      && receiver.width() == savedWidth, "the actual preset reload preserves the intended Width");
    };

    run (first, second, mainReturn, "Darwin same-window Return z");
    run (second, first, keypadEnter, "Darwin same-window keypad z");
}

void confirmReplacement (Fixture& test, unsigned short opener, unsigned short other)
{
    Window window (test);
    const juce::String name = opener == mainReturn ? "Replace via Return" : "Replace via keypad";
    editExisting (test, window, name);
    const auto file = presetFile (name);
    const auto baseline = bytes (test, file);
    window.open();
    window.openDialog();
    const auto state = window.state();
    const auto width = window.width();
    const auto [r, c, a, w, m] = window.effects();
    auto* original = test.keyEvent (window.view(), opener, true);
    test.dispatch (window.view(), original, true);
    test.saveFence();
    const presetChoice::Buttons question (*window.nameField);
    test.require (question.exposesActions (name) && question.replace->hasKeyboardFocus (false)
                  && window.effects() == std::tuple { r + 1, c + 1, a, w, m } && bytes (test, file) == baseline,
                  "field Return focused accessible Replace without writing");

    KeyWitness witness;
    const Listen observe (*question.replace, witness);
    const auto rejected = [&] (unsigned short key, bool repeat) {
        const auto prior = witness.returns;
        down (test, window, key, repeat);
        test.saveFence();
        test.require (witness.returns > prior && witness.fresh == 0 && question.matches (name)
                      && question.replace->hasKeyboardFocus (false) && window.state() == state
                      && window.effects() == std::tuple { r + 1, c + 1, a, w, m } && bytes (test, file) == baseline,
                      "held or overlapping native Return reached Replace but could not submit");
    };
    rejected (opener, true);
    rejected (other, false);
    up (test, window, opener);
    rejected (other, true);
    up (test, window, other);
    test.dispatch (window.view(), original, true);
    test.saveFence();
    test.require (witness.fresh == 0 && window.effects() == std::tuple { r + 1, c + 1, a, w, m }
                  && bytes (test, file) == baseline, "redispatch of the opener could not replace the preset");

    down (test, window, opener, false, Delivery::equivalentThenKey);
    up (test, window, opener);
    test.saveFence();
    test.require (witness.fresh == 1 && window.effects() == std::tuple { r + 1, c + 1, a + 1, w + 1, m + 1 }
                  && question.replace == nullptr && question.cancel == nullptr && ! window.nameField->isShowing()
                  && bytes (test, file) != baseline, "one new confirmation replaced exactly once across redispatch");
    window.editWidth (0.125f);
    test.require (window.processor.getPresets().loadFile (file) == anamorph::PresetManager::OpResult::completed
                  && juce::exactlyEqual (window.width(), width), "reopened the replacement with the intended Width");
}

void confirmAfterSpace (Fixture& test, unsigned short key)
{
    Window window (test);
    const juce::String name = key == mainReturn ? "Space to Return" : "Space to keypad";
    editExisting (test, window, name);
    const auto file = presetFile (name);
    const auto prior = bytes (test, file);
    const auto width = window.width();
    window.open();
    window.openDialog();
    const auto state = window.state();
    const auto [r, c, a, w, m] = window.effects();
    window.saveButton->grabKeyboardFocus();
    test.require (window.saveButton->hasKeyboardFocus (false), "Save has shortcut focus");
    auto* view = window.view();
    auto* shortcut = test.keyEvent (view, kVK_Space, true, false, NSEventModifierFlagControl | NSEventModifierFlagShift);
    test.dispatch (view, shortcut, true);
    test.saveFence();
    const presetChoice::Buttons question (*window.nameField);
    const auto unchanged = [&] {
        test.require (window.effects() == std::tuple { r, c + 1, a, w, m } && bytes (test, file) == prior
                      && question.matches (name) && question.replace->hasKeyboardFocus (false)
                      && window.state() == state, "Space opened the question without writing");
    };
    unchanged();

    // A modifier change clears JUCE's generic down list. It is not a Space up.
    auto* modifiers = [NSEvent keyEventWithType: NSEventTypeFlagsChanged location: NSZeroPoint modifierFlags: 0
                                     timestamp: test.timestamp() windowNumber: view.window.windowNumber context: nil
                                    characters: @"" charactersIgnoringModifiers: @"" isARepeat: NO keyCode: kVK_Control];
    test.require (modifiers != nil && modifiers.window == view.window, "modifier release targets this AppKit peer");
    [view flagsChanged: modifiers];
    KeyWitness witness;
    const Listen observe (*question.replace, witness);
    const auto reject = [&] {
        const auto before = witness.returns;
        down (test, window, key);
        up (test, window, key);
        test.saveFence();
        test.require (witness.returns > before, "Return reached Replace while the Space release was unproved");
        unchanged();
    };
    reject();
    up (test, window, kVK_Space, false);
    reject();
    up (test, window, kVK_Space);

    down (test, window, key);
    up (test, window, key);
    test.saveFence();
    test.require (window.effects() == std::tuple { r, c + 1, a + 1, w + 1, m + 1 } && bytes (test, file) != prior
                  && question.replace == nullptr && question.cancel == nullptr && ! window.nameField->isShowing(),
                  "one fresh Return after Space release committed the replacement");
    window.editWidth (0.125f);
    test.require (window.processor.getPresets().loadFile (file) == anamorph::PresetManager::OpResult::completed
                  && juce::exactlyEqual (window.width(), width), "fresh Save restored the exact edited Width");
    std::printf ("AppKit Space opener: key=0x%02x held-rejected=1 unproved-up-rejected=1 released-saves=1\n",
                 static_cast<unsigned> (key));
}

void focusAndLifetime (Fixture& test)
{
    Window first (test);
    Window second (test);
    const juce::String name = "Darwin focus replay";
    editExisting (test, first, name);
    const auto file = presetFile (name);
    const auto original = bytes (test, file);
    first.open();
    first.editor().grabKeyboardFocus();
    down (test, first, mainReturn);
    first.openDialog();
    const auto firstBefore = first.effects();

    second.open();
    second.openDialog();
    const juce::String isolatedName = "Darwin second isolated dialog";
    second.nameField->setText (isolatedName);
    const auto secondBefore = second.effects();
    test.require (! first.nameField->hasKeyboardFocus (false), "the second AppKit window displaced the first editor's focus");
    down (test, second, mainReturn, true);
    up (test, second, mainReturn);
    test.saveFence();
    test.require (second.effects() == secondBefore && second.nameField->isShowing()
                  && ! presetFile (isolatedName).exists(), "the first opener gave the second peer no Save authority");
    second.close();

    first.focus();
    first.nameField->grabKeyboardFocus();
    test.waitFor ([&] { return first.nameField->hasKeyboardFocus (false); }, "first Save field regained focus");
    down (test, first, mainReturn, true);
    test.saveFence();
    test.require (first.effects() == firstBefore && bytes (test, file) == original,
                  "focus return alone supplies no release or Save authority");
    up (test, first, mainReturn);
    up (test, first, keypadEnter);

    KeyWitness witness;
    const Listen observe (*first.nameField, witness);
    down (test, first, keypadEnter);
    test.require (witness.fresh == 1, "a fresh press after release and focus recovery reached the actual editor");
    first.close();
    test.saveFence();
    test.require (first.effects() == firstBefore && bytes (test, file) == original,
                  "destroying the old editor before its posted Return left no stale Save command");
    first.open();
    first.openDialog();
    up (test, first, keypadEnter);
    up (test, first, mainReturn);
    down (test, first, mainReturn);
    up (test, first, mainReturn);
    test.saveFence();
    const auto [returned, clicked, captured, saved, metadata] = firstBefore;
    test.require (first.effects() == std::tuple { returned + 1, clicked + 1, captured, saved, metadata }
                  && bytes (test, file) == original, "reopened editor asked without touching the existing preset");
    presetChoice::confirm (test, *first.nameField, name);
    test.saveFence();
    test.require (first.effects() == std::tuple { returned + 1, clicked + 1, captured + 1, saved + 1, metadata + 1 }
                  && ! first.nameField->isShowing() && bytes (test, file) != original,
                  "a fresh reopened editor can Save once after proving release in its own scope");
}

void pendingAndRetry (Fixture& test)
{
    Window window (test);
    window.open();
    window.openDialog();
    const juce::String pendingName = "Darwin pending replay";
    window.nameField->setText (pendingName);
    const auto pending = presetFile (pendingName);
    const auto [returned, clicked, captured, written, published] = window.effects();
    {
        const AnamorphAudioProcessor::ScopedUserTransaction transaction (window.processor);
        down (test, window, mainReturn);
        up (test, window, mainReturn);
        test.saveFence();
        test.require (window.effects() == std::tuple { returned + 1, clicked + 1, captured, written, published }
                      && ! pending.exists() && ! window.saveButton->isEnabled(),
                      "one admitted Return reaches the pending Save owner without claiming completion");
        closeWithEscape (test, window);
        window.openDialog();
        window.nameField->setText ("Darwin newer dialog");
    }
    test.saveFence();
    test.require (window.effects() == std::tuple { returned + 1, clicked + 1, captured + 1, written + 1, published + 1 }
                  && pending.existsAsFile() && window.nameField->isShowing()
                  && window.nameField->getText() == "Darwin newer dialog",
                  "completion wrote its own pending preset once and left the newer dialog intact");

    const auto path = presetFile (window.nameField->getText());
    // Insert the same obstruction after initial admission. An existing
    // directory at inspection would now fail before the capture witness.
    auto& hook = window.processor.getPresets().beforeStateCapture;
    const auto capture = hook;
    bool blocked = false;
    hook = [&] {
        if (capture) capture();
        blocked = path.createDirectory().wasOk();
    };
    down (test, window, keypadEnter);
    up (test, window, keypadEnter);
    test.saveFence();
    hook = capture;
    test.require (blocked, "created the test-owned non-file destination during capture");
    test.require (window.effects() == std::tuple { returned + 2, clicked + 2, captured + 2, written + 1, published + 1 }
                  && path.isDirectory() && window.nameField->isShowing() && window.saveButton->isEnabled(),
                  "failed write left the intended dialog enabled for retry and metadata intact");
    test.require (path.deleteFile(), "removed the empty test-owned obstruction");
    down (test, window, keypadEnter, false, Delivery::equivalentThenKey);
    up (test, window, keypadEnter);
    test.saveFence();
    test.require (window.effects() == std::tuple { returned + 3, clicked + 3, captured + 3, written + 2, published + 2 }
                  && path.existsAsFile() && ! window.nameField->isShowing(),
                  "a distinct fresh press retried the formerly failed write exactly once");
}

void mouseAndEscape (Fixture& test)
{
    Window window (test);
    window.open();
    window.openDialog();
    const juce::String name = "Darwin mouse replay";
    window.nameField->setText (name);
    const auto file = presetFile (name);
    const auto before = window.effects();
    down (test, window, mainReturn, false, Delivery::key, false);
    up (test, window, mainReturn, false);
    test.saveFence();
    test.require (window.effects() == before && ! file.exists() && window.nameField->isShowing(),
                  "unproved Return leaves the mouse and Escape routes intact");
    closeWithEscape (test, window);
    test.require (window.effects() == before && ! file.exists(), "Escape never submits a pending name");
    window.openDialog();
    window.nameField->setText (name);
    mouseSave (test, window, file);
    const auto [returned, clicked, captured, written, published] = before;
    test.require (window.effects() == std::tuple { returned, clicked + 1, captured + 1, written + 1, published + 1 }
                  && file.existsAsFile() && ! window.nameField->isShowing(), "AppKit mouse Save completed once");
}
}

int runEditorDarwinReturnKeyTests (bool comparison)
{
    @autoreleasepool
    {
       #if defined (JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION) && ANAMORPH_DARWIN_CONFIRMATION_TEST
        const bool protectedBuild = true;
       #else
        const bool protectedBuild = false;
       #endif
        if (comparison == protectedBuild)
        {
            std::fprintf (stderr, "Darwin Save replay selected the wrong prepared JUCE profile\n");
            return 2;
        }
        Fixture test;
        if (! comparison) test.textTrace = openPumpTrace();
        [NSApplication sharedApplication];
        if (! [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular])
        {
            std::fprintf (stderr, "AppKit Save replay could not activate the test process as a regular application\n");
            return 2;
        }

        auto* messages = juce::MessageManager::getInstance();
        int result = 2;
        const auto run = [&] {
            try
            {
                test.require (NSApp.isRunning, "AppKit's application event loop is running before replay");
                juce::Process::makeForegroundProcess();
                if (! comparison)
                {
                    sameWindowEquivalentRouting (test);
                    overlap (test, mainReturn, keypadEnter, false);
                    overlap (test, keypadEnter, mainReturn, true);
                    focusAndLifetime (test);
                    pendingAndRetry (test);
                    confirmReplacement (test, mainReturn, keypadEnter);
                    confirmReplacement (test, keypadEnter, mainReturn);
                    confirmAfterSpace (test, mainReturn);
                    confirmAfterSpace (test, keypadEnter);
                }
                mouseAndEscape (test);
                std::printf ("%d checks, 0 failure(s) in test-owned AppKit peer replay\n", test.checks);
                result = 0;
            }
            catch (const std::exception& error)
            {
                std::fprintf (stderr, "AppKit Save replay failed at check %d: %s\n", test.checks, error.what());
                result = 1;
            }
            messages->stopDispatchLoop();
        };
        // Start outside JUCE's async source. The fixture's nested waits must
        // be able to service that source to observe both Save callbacks.
        auto* timer = [NSTimer timerWithTimeInterval: 0.001 repeats: NO block: ^(NSTimer*) { run(); }];
        if (timer == nil)
        {
            std::fprintf (stderr, "AppKit Save replay could not schedule the fixture on the application event loop\n");
            return 2;
        }
        [NSRunLoop.mainRunLoop addTimer: timer forMode: NSDefaultRunLoopMode];
        messages->runDispatchLoop();
        [timer invalidate];
        return result;
    }
}
