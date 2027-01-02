#pragma once

#if JUCE_LINUX
#include <X11/Xlib.h>
#include <X11/extensions/XKB.h>
#include <X11/keysym.h>
#include <charconv>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <optional>
#include <stdexcept>
#include <sys/socket.h>
#include <tuple>

namespace editor_return_key_tests
{
inline constexpr int x11PressEvent = KeyPress;
#undef KeyPress

// Call after key dispatch returns. A text editor Return command may post a
// button command. Two queue boundaries let both commands run before a
// rejection is accepted or a different input is allowed to save.
static std::shared_ptr<bool> fencePostedSaveCommands()
{
    auto observed = std::make_shared<bool> (false);
    if (! juce::MessageManager::callAsync ([observed] {
        juce::ignoreUnused (juce::MessageManager::callAsync ([observed] { *observed = true; }));
    }))
        throw std::runtime_error ("Could not post Save dispatch fence");
    return observed;
}

// Load the X11/XTest entry points only in this explicit test. The product and
// the portable State suite do not acquire a new link or display dependency.
struct X11
{
    using Display = ::Display;
    juce::DynamicLibrary xlib { "libX11.so.6" };
    juce::DynamicLibrary xtest { "libXtst.so.6" };

    template<class Fn>
    static Fn* symbol (juce::DynamicLibrary& lib, const char* name)
    {
        auto* p = lib.getFunction (name);
        if (p == nullptr) throw std::runtime_error (name);
        return reinterpret_cast<Fn*> (p);
    }

    int (*close) (Display*) = symbol<int (Display*)> (xlib, "XCloseDisplay");
    int (*flush) (Display*) = symbol<int (Display*)> (xlib, "XFlush");
    int (*sync) (Display*, int) = symbol<int (Display*, int)> (xlib, "XSync");
    int (*queryKeys) (Display*, char*) = symbol<int (Display*, char*)> (xlib, "XQueryKeymap");
    int (*focusWindow) (Display*, unsigned long, int, unsigned long)
        = symbol<int (Display*, unsigned long, int, unsigned long)> (xlib, "XSetInputFocus");
    unsigned char (*translate) (Display*, unsigned long)
        = symbol<unsigned char (Display*, unsigned long)> (xlib, "XKeysymToKeycode");
    int (*setRepeatRate) (Display*, unsigned int, unsigned int, unsigned int)
        = symbol<int (Display*, unsigned int, unsigned int, unsigned int)> (xlib, "XkbSetAutoRepeatRate");
    decltype (&XGetKeyboardControl) keyboardControl = symbol<decltype (XGetKeyboardControl)> (xlib, "XGetKeyboardControl");
    decltype (&XChangeKeyboardControl) changeKeyboardControl = symbol<decltype (XChangeKeyboardControl)> (xlib, "XChangeKeyboardControl");
    int (*keyEvent) (Display*, unsigned int, int, unsigned long)
        = symbol<int (Display*, unsigned int, int, unsigned long)> (xtest, "XTestFakeKeyEvent");
    int (*buttonEvent) (Display*, unsigned int, int, unsigned long)
        = symbol<int (Display*, unsigned int, int, unsigned long)> (xtest, "XTestFakeButtonEvent");
    int (*motion) (Display*, int, int, int, unsigned long)
        = symbol<int (Display*, int, int, int, unsigned long)> (xtest, "XTestFakeMotionEvent");
    Display* display = symbol<Display* (const char*)> (xlib, "XOpenDisplay") (nullptr);

    ~X11() { if (display != nullptr) close (display); }

    bool isPrivateDisplay() { return isPrivateDisplay (display); }

    bool isPrivateDisplay (Display* candidate)
    {
        // Check the Unix transport's peer, independently of the DISPLAY name.
        const auto* value = std::getenv ("ANAMORPH_TEST_XVFB_PID");
        int expectedPid = 0;
        if (value != nullptr)
        {
            const auto* end = value + std::strlen (value);
            const auto parsed = std::from_chars (value, end, expectedPid);
            if (parsed.ec != std::errc {} || parsed.ptr != end)
                expectedPid = 0;
        }

        if (candidate != nullptr && expectedPid > 0)
        {
            const auto connection = symbol<int (Display*)> (xlib, "XConnectionNumber");
            struct ucred peer {};
            socklen_t size = sizeof peer;
            if (getsockopt (connection (candidate), SOL_SOCKET, SO_PEERCRED, &peer, &size) == 0
                && size == sizeof peer && peer.pid == expectedPid)
                return true;
        }
        return false;
    }

    void focus (juce::Component& window)
    {
        focusWindow (display, static_cast<unsigned long> (reinterpret_cast<std::uintptr_t> (
                       window.getPeer()->getNativeHandle())), 2 /* RevertToParent */, 0);
        flush (display);
    }

    void key (unsigned long keysym, int down, unsigned long serverDelayMs = 0)
    {
        const auto code = translate (display, keysym);
        if (code == 0 || keyEvent (display, code, down, serverDelayMs) == 0) throw std::runtime_error ("XTest key injection");
        flush (display);
    }

    bool isDown (unsigned long keysym) const
    {
        char keys[32] {};
        const auto code = translate (display, keysym);
        if (code == 0 || queryKeys (display, keys) == 0) throw std::runtime_error ("XQueryKeymap");
        return (static_cast<unsigned char> (keys[code / 8]) & (1u << (code % 8))) != 0;
    }

    void tap (unsigned long keysym) { key (keysym, 1); key (keysym, 0); }

    int repeatMode() const
    {
        XKeyboardState state {};
        return keyboardControl (display, &state) != 0 ? state.global_auto_repeat : -1;
    }

    bool setRepeatMode (int mode)
    {
        XKeyboardControl settings {};
        settings.auto_repeat_mode = mode;
        return changeKeyboardControl (display, KBAutoRepeatMode, &settings) != 0 && repeatMode() == mode;
    }

    void click (juce::Point<int> screen)
    {
        if (motion (display, -1, screen.x, screen.y, 0) == 0
            || buttonEvent (display, 1, 1, 0) == 0 || buttonEvent (display, 1, 0, 0) == 0)
            throw std::runtime_error ("XTest click injection");
        flush (display);
    }
};

struct ScopedNoRepeat
{
    explicit ScopedNoRepeat (X11& connection) : x (connection), original (x.repeatMode()) {}

    ~ScopedNoRepeat()
    {
        if (original != -1) check (x.setRepeatMode (original), "Return control: restore private Xvfb repeat setting");
    }

    X11& x;
    const int original;
};

template<typename T, class Match>
static T* find (juce::Component& root, const Match& matches, bool visible = true)
{
    if (auto* c = dynamic_cast<T*> (&root); c != nullptr && (! visible || c->isShowing()) && matches (*c))
        return c;
    for (auto* child : root.getChildren())
        if (auto* found = find<T> (*child, matches, visible)) return found;
    return nullptr;
}

struct Events final : juce::AudioProcessorParameter::Listener, juce::Button::Listener
{
    int writes = 0, gestures = 0, clicks = 0, saveClicks = 0;
    void parameterValueChanged (int, float) override { ++writes; }
    void parameterGestureChanged (int, bool) override { ++gestures; }
    void buttonClicked (juce::Button* button) override
    {
        ++clicks;
        if (button->getButtonText() == "Save") ++saveClicks;
    }

    void listen (juce::Component& root, bool attach)
    {
        if (auto* b = dynamic_cast<juce::Button*> (&root))
        {
            if (attach) b->addListener (this); else b->removeListener (this);
        }
        for (auto* child : root.getChildren()) listen (*child, attach);
    }
};

struct NativeWindow
{
    std::unique_ptr<AnamorphAudioProcessor> proc { std::make_unique<AnamorphAudioProcessor>() };
    Events events;
    juce::DocumentWindow window { "Anamorph Return regression", juce::Colours::black, 0 };
    int loads = 0, metadata = 0, captures = 0, saves = 0;

    NativeWindow()
    {
        for (auto* p : proc->getParameters()) p->addListener (&events);
        auto& pm = proc->getPresets();
        pm.onLoaded = [this, old = pm.onLoaded] { ++loads; if (old) old(); };
        pm.beforeStateCapture = [this, old = pm.beforeStateCapture] { ++captures; if (old) old(); };
        pm.onSaved = [this, old = pm.onSaved] { ++saves; if (old) old(); };
        pm.onMetaChanged = [this, old = pm.onMetaChanged] (auto change) { ++metadata; if (old) old (change); };
        proc->prepareToPlay (48000.0, 128);
    }

    ~NativeWindow()
    {
        close();
        for (auto* p : proc->getParameters()) p->removeListener (&events);
        proc->releaseResources();
    }

    juce::AudioProcessorEditor& editor() { return *static_cast<juce::AudioProcessorEditor*> (window.getContentComponent()); }

    void open (X11& x)
    {
        window.setUsingNativeTitleBar (true);
        window.setContentOwned (proc->createEditor(), true);
        events.listen (editor(), true);
        window.setTopLeftPosition (64, 48);
        window.setVisible (true);
        window.toFront (true);
        x.focus (window);
    }

    void close()
    {
        if (window.getContentComponent() != nullptr)
        {
            events.listen (editor(), false);
            proc->editorBeingDeleted (&editor());
            window.clearContentComponent();
        }
        window.setVisible (false);
    }

    float raw (const char* id) const { return proc->getAPVTS().getRawParameterValue (id)->load(); }
    void set (const char* id, float v) const
    {
        auto* param = proc->getAPVTS().getParameter (id);
        param->setValueNotifyingHost (param->convertTo0to1 (v));
    }

    auto effects() const
    {
        return std::tuple (events.writes, events.gestures, events.clicks, loads, metadata,
                           proc->getInternal().generation(), proc->abActiveSlot(), proc->canUndo(), proc->canRedo());
    }
};

class Fixture final : private juce::Timer
{
public:
    explicit Fixture (bool checkQueuedHandoff) : queuedHandoff (checkQueuedHandoff) {}

    void run()
    {
        require (x.isPrivateDisplay(), "XTest requires scripts/run-x11-key-probe.py and its private Xvfb connection");
        primary.open (x);
        makeSteps();
        startTimer (160);
        juce::MessageManager::getInstance()->runDispatchLoop();
        check (completed, "Return: all native peer scenarios ran");
    }

private:
    struct KeyWitness final : juce::KeyListener
    {
        explicit KeyWitness (int code) : keyCode (code) {}
        int keyCode;
        int deliveries = 0;
        int releases = 0;
        bool keyPressed (const juce::KeyPress& key, juce::Component*) override
        {
            if (key.isKeyCode (keyCode)) ++deliveries;
            return false;
        }
        bool keyStateChanged (bool isDown, juce::Component*) override
        {
            if (! isDown) ++releases;
            return false;
        }
    };

    X11 x;
    std::optional<ScopedNoRepeat> queuedNoRepeat;
    KeyWitness returnDelivery { juce::KeyPress::returnKey };
    KeyWitness afterReleaseDelivery { juce::KeyPress::endKey };
    KeyWitness transportDelivery { juce::KeyPress::spaceKey };
    NativeWindow primary;
    std::unique_ptr<NativeWindow> second;
    juce::Component::SafePointer<juce::TextEditor> heldSaveField;
    std::vector<std::function<void()>> steps;
    std::size_t next = 0;
    const bool queuedHandoff;
    bool completed = false;
    decltype (primary.effects()) before {};
    int expectedWrites = 0, expectedGestures = 0, expectedLoads = 0, expectedMeta = 0, expectedSaveClicks = 0;

    static void require (bool ok, const char* label)
    {
        check (ok, label);
        if (! ok) throw std::runtime_error (label);
    }

    template<class T, class Match>
    T& get (const Match& matches, const char* label, bool visible = true)
    {
        auto* c = find<T> (primary.editor(), matches, visible);
        if (c == nullptr) require (false, label);
        return *c;
    }

    auto& button (const char* name)
    {
        return get<juce::Button> ([name] (auto& b) { return b.getButtonText() == name; }, name);
    }

    auto& byId (const char* id)
    {
        return get<juce::Component> ([id] (auto& c) { return c.getComponentID() == id; }, id);
    }

    auto& combo (const char* item)
    {
        return get<juce::ComboBox> ([item] (auto& c) {
            for (int i = 0; i < c.getNumItems(); ++i) if (c.getItemText (i) == item) return true;
            return false;
        }, item);
    }

    bool about() { return find<juce::HyperlinkButton> (primary.editor(), [] (auto&) { return true; }) != nullptr; }
    bool settings() { return find<juce::Button> (primary.editor(), [] (auto& b) { return b.getButtonText() == "Tooltips"; }) != nullptr; }
    static bool modal() { return juce::Component::getNumCurrentlyModalComponents() != 0; }

    void click (juce::Component& c) { x.click (c.localPointToGlobal (c.getLocalBounds().getCentre())); }
    void dismissOverlay() { x.click (primary.editor().localPointToGlobal (juce::Point<int> { 4, primary.editor().getHeight() / 2 })); }
    void remember() { before = primary.effects(); }
    void expectIdle (const char* label, bool menuOpen = false)
    {
        // The active scope, editor overlays and preset callbacks are checked
        // separately below. State, command, gesture and click counts must stay put.
        require (primary.effects() == before && modal() == menuOpen, label);
    }

    void finish()
    {
        queuedNoRepeat.reset();
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }

    void expectFreshSave (const juce::File& file, const char* label)
    {
        const bool complete = file.existsAsFile() && primary.metadata == expectedMeta
                           && primary.events.saveClicks == expectedSaveClicks
                           && primary.proc->getPresets().currentName() == file.getFileNameWithoutExtension()
                           && heldSaveField != nullptr && ! heldSaveField->isShowing();
        if (waitForQueuedSave (! complete && primary.metadata <= expectedMeta
                              && primary.events.saveClicks <= expectedSaveClicks)) return;
        require (complete, label);
    }

    void timerCallback() override
    {
        try
        {
            if (next < steps.size()) steps[next++]();
            else { completed = true; finish(); }
        }
        catch (const std::exception& e)
        {
            std::printf ("Return native step %zu: %s\n", next, e.what());
            finish();
        }
    }

    void makeSteps()
    {
        const auto step = [this] (auto fn) { steps.emplace_back (std::move (fn)); };
        const auto tap = [this, step] (unsigned long key) { step ([this, key] { x.tap (key); }); };
        const auto idle = [this, step, tap] (const char* label, unsigned long key = XK_Return)
        {
            step ([this] { remember(); });
            tap (key);
            step ([this, label] { expectIdle (label); });
        };
        const auto clickName = [this, step] (const char* name) { step ([this, name] { click (button (name)); }); };
        const auto clickId = [this, step] (const char* id) { step ([this, id] { click (byId (id)); }); };
        const auto focusName = [this, step] (const char* name) { step ([this, name] { button (name).grabKeyboardFocus(); }); };
        const auto checkMenu = [step] { step ([] { require (modal(), "Return control: actual popup opened"); }); };
        const auto afterMenu = [step] { step ([] { require (! modal(), "Return: menu closed"); }); };
        const auto closedCombo = [this, step, tap] (const char* item, const char* label, unsigned long key)
        {
            step ([this, item] {
                auto& box = combo (item);
                require (box.hasKeyboardFocus (false), "Return control: focus restored to the closed dropdown");
                returnDelivery.deliveries = 0;
                box.addKeyListener (&returnDelivery);
                remember();
            });
            tap (key);
            step ([this, item, label] {
                combo (item).removeKeyListener (&returnDelivery);
                require (returnDelivery.deliveries == 1, "Return control: key delivered to the closed dropdown");
                expectIdle (label);
            });
        };

        step ([this] { primary.editor().grabKeyboardFocus(); });
        step ([this] {
            require (byId ("ghost").hasKeyboardFocus (false), "Return control: editor handoff selects the title");
            remember();
        });
        tap (XK_Return);
        step ([this] {
            require (! about(), "Return: initially focused title must not open About");
            expectIdle ("Return: initial focus has no click or write");
        });

        tap (XK_Tab);
        step ([this] { require (! byId ("ghost").hasKeyboardFocus (false), "Return control: Tab moves focus"); });
        idle ("Return: Tab navigation grants no activation");
        step ([this] { x.key (XK_Shift_L, 1); x.tap (XK_Tab); x.key (XK_Shift_L, 0); });
        idle ("Return: Shift+Tab navigation grants no activation");

        clickId ("ghost");
        step ([this] {
            require (about(), "Return control: mouse opens About");
            auto& link = get<juce::HyperlinkButton> ([] (auto&) { return true; }, "About link");
            const juce::URL empty;
            require (! empty.isWellFormed(), "Return control: browser URL is disabled");
            link.setURL (empty);
            click (link);
        });
        step ([this] {
            auto& link = get<juce::HyperlinkButton> ([] (auto&) { return true; }, "About link");
            require (link.hasKeyboardFocus (false), "Return control: the clicked hyperlink owns focus");
        });
        idle ("Return: keypad Enter does not dispatch the About link", XK_KP_Enter);
        step ([this] {
            auto& link = get<juce::HyperlinkButton> ([] (auto&) { return true; }, "About link");
            expectedMeta = primary.events.clicks + 1;
            require (link.getAccessibilityHandler()->getActions().invoke (juce::AccessibilityActionType::press),
                     "Return: the focused hyperlink retains its explicit accessibility press action");
        });
        step ([this] { require (primary.events.clicks == expectedMeta, "Return: accessibility press dispatches once");
                       dismissOverlay(); });
        idle ("Return: closing About cannot reactivate a control");

        clickName ("Settings");
        step ([this] { require (settings(), "Return control: mouse opens Settings"); });
        for (const char* name : { "Tooltips", "UI Animations" })
        {
            clickName (name);
            clickName (name); // mouse click on an already focused control
            step ([this, name] { require (button (name).hasKeyboardFocus (false), name); });
            idle (name, XK_KP_Enter);
        }
        step ([this] {
            combo ("4x").grabKeyboardFocus();
            remember();
            x.key (XK_Alt_L, 1);
            x.tap (XK_Down);
            x.key (XK_Alt_L, 0);
        });
        checkMenu();
        step ([this] { expectIdle ("Alt+Down opens Oversampling without a parameter edit", true); });
        tap (XK_Down);
        tap (XK_Down);
        tap (XK_KP_Enter);
        step ([this] { require (! modal() && primary.proc->getInternal().oversampleIndex() == 1, "Return: Oversampling confirms 2x"); });
        closedCombo ("4x", "Return: closed Oversampling box stays closed", XK_Return);
        step ([this] { dismissOverlay(); });
        idle ("Return: closing Settings does not open either overlay");
        step ([this] { require (! settings() && ! about(), "Return: overlays remain closed"); });

        for (const char* id : { "metersicon", "bypass" })
        {
            clickId (id);
            step ([this, id] { require (byId (id).hasKeyboardFocus (false), id); });
            idle (id);
        }
        step ([this] {
            primary.window.addKeyListener (&transportDelivery);
            remember();
        });
        tap (XK_space);
        step ([this] {
            primary.window.removeKeyListener (&transportDelivery);
            require (transportDelivery.deliveries == 1, "Unmodified Space is forwarded past the focused Bypass control");
            expectIdle ("Unmodified Space does not toggle Bypass");
        });
        step ([this] {
            require (byId ("bypass").hasKeyboardFocus (false) && primary.raw (pid::bypass) > .5f,
                     "Keyboard activation control: Bypass owns focus and is engaged");
            expectedWrites = primary.events.writes + 1;
            expectedGestures = primary.events.gestures + 2;
            x.key (XK_Control_L, 1);
            x.key (XK_Shift_L, 1);
            x.tap (XK_space);
            x.key (XK_Shift_L, 0);
            x.key (XK_Control_L, 0);
        });
        step ([this] {
            require (primary.raw (pid::bypass) < .5f && primary.events.writes == expectedWrites
                     && primary.events.gestures == expectedGestures, "Ctrl+Shift+Space toggles focused Bypass once");
        });
        clickName ("Adv");
        step ([this] { require (primary.raw (pid::advancedMode) > .5f, "Return control: Advanced is active"); });
        idle ("Return: Advanced toggle remains unchanged");
        clickName ("On");
        idle ("Return: Multiband toggle remains unchanged");
        clickName ("Apply Gain");
        idle ("Return: Apply Gain does not repeat");
        for (const char* name : { "Copy", "↺", "↻", "‹", "›" })
        {
            focusName (name);
            idle (name);
        }

        step ([this] {
            auto& ab = get<juce::Component> ([] (auto& c) {
                auto* tip = dynamic_cast<juce::TooltipClient*> (&c);
                return tip != nullptr && tip->getTooltip() == "A/B Compare";
            }, "A/B");
            click (ab);
        });
        idle ("Return: A/B does not toggle a second time");

        // Open the custom preset popup and observe a single production load.
        clickId ("presetname");
        checkMenu();
        step ([this] { expectedLoads = primary.loads + 1; x.tap (XK_Down); x.tap (XK_Down); });
        tap (XK_Return);
        step ([this] {
            require (! modal() && primary.loads == expectedLoads
                && primary.proc->getPresets().currentName() == "Gentle Width", "Return: custom preset menu loads once");
        });
        idle ("Return: a completed preset menu stays closed");

        step ([this] {
            click (combo ("Chorus"));
            expectedWrites = primary.events.writes + 1;
            expectedGestures = primary.events.gestures + 2;
        });
        checkMenu();
        tap (XK_Down);
        tap (XK_Return);
        step ([this] {
            require (! modal() && primary.raw (pid::algorithm) < .5f && primary.events.writes == expectedWrites
                     && primary.events.gestures == expectedGestures, "Return: Widen Algorithm changes once in one gesture");
        });
        closedCombo ("Chorus", "Return: a completed Widen Algorithm dropdown stays closed", XK_Return);

        step ([this] { click (combo ("Chorus")); });
        checkMenu();
        tap (XK_Escape);
        afterMenu();
        closedCombo ("Chorus", "Return: an escaped dropdown stays closed", XK_KP_Enter);

        // Enter through the native peer; opening the inline field here uses the
        // same production Label callback as the mouse route.
        step ([this] { primary.set (pid::algorithm, 2.f); });
        step ([this] {
            auto& knob = get<juce::Slider> ([] (auto& s) { return s.getTitle() == "Depth"; }, "Depth knob");
            auto* label = find<juce::Label> (knob, [] (auto&) { return true; });
            require (label != nullptr, "Return control: slider value label");
            label->showEditor();
            auto* field = label->getCurrentTextEditor();
            require (field != nullptr && field->hasKeyboardFocus (false), "Return control: numeric field owns focus");
            field->setText ("37");
            expectedWrites = primary.events.writes + 1;
            expectedGestures = primary.events.gestures + 2;
        });
        tap (XK_KP_Enter);
        step ([this] {
            require (! modal() && std::abs (primary.raw (pid::chorusDepth) - .37f) < 1.e-6f
                     && primary.events.writes == expectedWrites && primary.events.gestures == expectedGestures,
                     "Return: numeric edit commits exactly once");
        });
        idle ("Return: a completed numeric edit opens no overlay");

        step ([this] { primary.set (pid::advancedMode, 1.f); primary.set (pid::mbBands, 2.f); });
        step ([this] {
            using Imager = anamorph::gui::SpectrumImager;
            using Visual = anamorph::gui::ScopeVisualTestAccess;
            auto& imager = get<Imager> ([] (auto&) { return true; }, "Multiband imager");
            const auto point = Visual::chip (imager, 0).getCentre();
            const auto now = juce::Time::getCurrentTime();
            imager.mouseDoubleClick ({ juce::Desktop::getInstance().getMainMouseSource(),
                                        point, juce::ModifierKeys::leftButtonModifier,
                                        1.f, 0.f, 0.f, 0.f, 0.f, &imager, &imager, now, point, now, 2, false });
            auto* field = find<juce::TextEditor> (imager, [] (auto&) { return true; });
            require (field != nullptr && field->hasKeyboardFocus (false), "Return control: frequency editor owns focus");
            field->setText ("300");
            expectedWrites = primary.events.writes + 1;
            expectedGestures = primary.events.gestures + 2;
        });
        tap (XK_Return);
        step ([this] {
            require (std::abs (primary.raw (pid::mbFreqLow) - 300.f) < .002f
                     && primary.events.writes == expectedWrites && primary.events.gestures == expectedGestures,
                     "Return: Multiband frequency edit commits exactly once");
        });
        idle ("Return: a completed frequency edit opens no overlay");
        step ([this] { primary.set (pid::advancedMode, 0.f); });

        // The preset menu owns the opening path for the Save name overlay.
        const auto selectSave = [this, clickId, checkMenu, step]
        {
            clickId ("presetname");
            checkMenu();
            step ([this] {
                for (int i = 0; i <= primary.proc->getPresets().entries().size(); ++i) x.tap (XK_Down);
            });
        };
        const auto openSave = [this, selectSave, step, tap] (const char* name)
        {
            selectSave();
            tap (XK_Return);
            step ([this, name] {
                auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "Save name field");
                field.setText (name);
                expectedMeta = primary.metadata + 1;
            });
        };
        openSave ("Return native save");
        step ([this] { x.tap (XK_Return); x.tap (XK_KP_Enter); }); // two confirmations already queued
        step ([this] {
            const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Return native save.anamorph");
            require (file.existsAsFile() && primary.metadata == expectedMeta
                     && find<juce::TextEditor> (primary.editor(), [] (auto&) { return true; }) == nullptr,
                     "Return: the active Save Preset name confirms exactly one save");
        });
        idle ("Return: after saving there is no additional command or file write");
        // The first Save just seeded an actual user file. Use native keys
        // and mouse events on the same peer. Do not drive button callbacks
        // directly or accept an idle test that never reached the question.
        const auto existing = anamorph::PresetManager::presetDirectory().getChildFile ("Return native save.anamorph");
        auto seed = std::make_shared<juce::MemoryBlock>();
        const auto beforeQuestion = std::make_shared<std::pair<int, int>>();
        step ([this, existing, seed, beforeQuestion] {
            require (existing.loadFileAsData (*seed) && ! seed->isEmpty(), "Replace has a known existing file");
            *beforeQuestion = { primary.captures, primary.saves };
            primary.set (pid::width, 1.3f);
        });
        openSave ("Return native save");
        tap (XK_Return);
        step ([this, existing, seed] {
            auto& replace = button ("Replace");
            auto& cancel = button ("Cancel");
            juce::MemoryBlock now;
            require (replace.hasKeyboardFocus (false) && replace.getRight() < cancel.getX()
                     && primary.metadata == expectedMeta - 1 && existing.loadFileAsData (now) && now == *seed,
                     "Return opens on Replace left, Cancel right with no write");
            auto& field = get<juce::TextEditor> ([] (auto& f) { return f.getTitle() == "SAVE PRESET"; }, "hidden Save field", false);
            require (presetChoice::Buttons (field).exposesActions ("Return native save"),
                     "two named and ordered actions expose the full target and consequence");
            require (static_cast<juce::Component&> (replace).keyPressed (juce::KeyPress (juce::KeyPress::returnKey)),
                     "a constructed Return reached the focused button");
            saveCommandFence = fencePostedSaveCommands();
            queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
        });
        step ([this, existing, seed, beforeQuestion] {
            if (waitForQueuedSave (! *saveCommandFence)) return;
            // Look at effects first. An accidental write could already have
            // destroyed the button, hiding the failure behind a lookup error.
            juce::MemoryBlock now;
            require (*saveCommandFence && existing.loadFileAsData (now) && now == *seed
                     && primary.captures == beforeQuestion->first && primary.saves == beforeQuestion->second
                     && primary.metadata == expectedMeta - 1,
                     "constructed Return left preset bytes, captures, saves and metadata unchanged");
            require (button ("Replace").hasKeyboardFocus (false), "constructed Return kept the question open");
        });
        tap (XK_Tab);
        step ([this] { require (button ("Cancel").hasKeyboardFocus (false), "Tab selects Cancel"); });
        step ([this] { x.key (XK_Shift_L, 1); x.tap (XK_Tab); x.key (XK_Shift_L, 0); });
        step ([this] { require (button ("Replace").hasKeyboardFocus (false), "Shift+Tab selects Replace"); });
        tap (XK_Tab);
        tap (XK_KP_Enter);
        step ([this, existing, seed] {
            auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "editing on Cancel");
            juce::MemoryBlock now;
            require (field.getText() == "Return native save" && primary.metadata == expectedMeta - 1
                     && existing.loadFileAsData (now) && now == *seed, "keypad Enter on Cancel only returns to editing");
        });
        tap (XK_Return);
        tap (XK_Escape);
        step ([this] {
            auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "editing on Escape");
            require (field.getText() == "Return native save", "Escape preserves the exact name");
        });
        tap (XK_Return);
        step ([this] {
            auto& replace = button ("Replace");
            replace.triggerClick();
            // Cancel before delivery. The stale posted command must drop
            // even when a new question is open before it can run.
            button ("Cancel").onClick();
            button ("Save").onClick();
        });
        step ([this, existing, seed] {
            juce::MemoryBlock now;
            require (button ("Replace").hasKeyboardFocus (false) && existing.loadFileAsData (now)
                     && now == *seed && primary.metadata == expectedMeta - 1, "prior posted Replace lost its authority");
            click (button ("Replace"));
        });
        step ([this, existing, seed] {
            juce::MemoryBlock now;
            require (existing.loadFileAsData (now) && now != *seed && primary.metadata == expectedMeta
                     && ! primary.proc->getPresets().isDirty(), "a real Replace click saves once");
            primary.set (pid::width, 1.1f);
        });
        openSave ("Return native save");
        tap (XK_Return);
        step ([this] {
            require (button ("Replace").hasKeyboardFocus (false), "intentional keyboard replacement has focus");
            x.key (XK_Control_L, 1); x.key (XK_Shift_L, 1); x.tap (XK_space);
            x.key (XK_Shift_L, 0); x.key (XK_Control_L, 0);
        });
        step ([this] {
            require (primary.metadata == expectedMeta && ! primary.proc->getPresets().isDirty()
                     && find<juce::TextEditor> (primary.editor(), [] (auto&) { return true; }) == nullptr,
                     "focused Ctrl+Shift+Space replaced once and closed the prompt");
        });
        openSave ("Return cancelled save");
        tap (XK_Escape);
        idle ("Return: cancelling the name field cannot later save it");
        step ([] {
            require (! anamorph::PresetManager::presetDirectory().getChildFile ("Return cancelled save.anamorph").existsAsFile(),
                     "Return: Escape cancelled the save");
        });

        // Real button shortcut, then just the modifiers up. Releasing an
        // unrelated key must not count as releasing the Space opener.
        const unsigned long confirmKeys[] { XK_Return, XK_KP_Enter };
        for (const auto key : confirmKeys)
        {
            auto priorBytes = std::make_shared<juce::MemoryBlock>();
            auto counts = std::make_shared<std::pair<int, int>>();
            step ([this, existing, priorBytes, counts, key] {
                require (existing.loadFileAsData (*priorBytes), "Space opener starts with a saved preset");
                *counts = { primary.captures, primary.saves };
                primary.set (pid::width, key == XK_Return ? 1.4f : 1.5f);
            });
            openSave ("Return native save");
            step ([this] {
                auto& save = button ("Save");
                save.grabKeyboardFocus();
                require (save.hasKeyboardFocus (false), "Save owns the Space shortcut");
                expectedSaveClicks = primary.events.saveClicks + 1;
                x.key (XK_Control_L, 1); x.key (XK_Shift_L, 1); x.key (XK_space, 1);
                x.key (XK_Shift_L, 0); x.key (XK_Control_L, 0);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, key] {
                if (waitForQueuedSave (! find<juce::Button> (primary.editor(), [] (auto& b) { return b.getButtonText() == "Replace"; }))) return;
                auto& replace = button ("Replace");
                require (primary.events.saveClicks == expectedSaveClicks
                         && replace.hasKeyboardFocus (false) && x.isDown (XK_space)
                         && ! x.isDown (XK_Control_L) && ! x.isDown (XK_Shift_L),
                         "Ctrl+Shift+Space opened Replace with only Space held");
                returnDelivery.deliveries = 0;
                replace.addKeyListener (&returnDelivery);
                x.tap (key);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this] {
                if (waitForQueuedSave (returnDelivery.deliveries == 0)) return;
                require (returnDelivery.deliveries == 1 && x.isDown (XK_space), "Return reached Replace over held Space");
                saveCommandFence = fencePostedSaveCommands();
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, existing, priorBytes, counts, key] {
                if (waitForQueuedSave (! *saveCommandFence)) return;
                juce::MemoryBlock now;
                const bool same = existing.loadFileAsData (now) && now == *priorBytes;
                const bool unchanged = same && primary.events.saveClicks == expectedSaveClicks
                                       && primary.captures == counts->first && primary.saves == counts->second
                                       && primary.metadata == expectedMeta - 1 && primary.proc->getPresets().isDirty();
                std::printf ("Held Space + %lu: fence=%d same-bytes=%d captures=%d saves=%d metadata=%d\n",
                             key, (int) *saveCommandFence, (int) same, primary.captures - counts->first,
                             primary.saves - counts->second, primary.metadata - (expectedMeta - 1));
                require (*saveCommandFence && unchanged,
                         "Return over held Space left bytes, captures, saves and metadata unchanged");
                auto& replace = button ("Replace");
                require (replace.hasKeyboardFocus (false), "Space overlap kept Replace focused");
                replace.removeKeyListener (&returnDelivery);
                x.key (XK_space, 0);
                x.tap (key);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, existing, priorBytes, counts] {
                if (waitForQueuedSave (primary.metadata < expectedMeta)) return;
                juce::MemoryBlock now;
                auto peer = std::make_unique<AnamorphAudioProcessor>();
                const auto value = [] (auto& p) { return p.getAPVTS().getParameter (pid::width)->getValue(); };
                require (! x.isDown (XK_space) && primary.metadata == expectedMeta
                         && primary.events.saveClicks == expectedSaveClicks
                         && primary.captures == counts->first + 1 && primary.saves == counts->second + 1
                         && existing.loadFileAsData (now) && now != *priorBytes
                         && peer->getPresets().loadFile (existing) == anamorph::PresetManager::OpResult::completed
                         && juce::exactlyEqual (value (*peer), value (*primary.proc)) && ! primary.proc->getPresets().isDirty()
                         && ! find<juce::Button> (primary.editor(), [] (auto& b) { return b.getButtonText() == "Replace"; }),
                         "fresh Return after Space up saved the edited Width exactly once");
            });
        }

        step ([this] {
            require (x.setRepeatRate (x.display, XkbUseCoreKbd, 250, 80) != 0,
                     "Return control: set repeat timings on the Xvfb keyboard");
        });
        for (const auto key : confirmKeys)
        {
            // Opening the question must not promote a held key or the other
            // physical key to a second confirmation. Witness the delivery.
            const unsigned long other = key == XK_Return ? XK_KP_Enter : XK_Return;
            auto priorBytes = std::make_shared<juce::MemoryBlock>();
            auto counts = std::make_shared<std::pair<int, int>>();
            step ([this, existing, priorBytes, key, counts] {
                require (existing.loadFileAsData (*priorBytes), "loaded the prior user preset for the held-key case");
                *counts = { primary.captures, primary.saves };
                primary.set (pid::width, key == XK_Return ? 1.2f : 1.3f);
            });
            openSave ("Return native save");
            step ([this, key] { x.key (key, 1); });
            step ([this] {
                auto& replace = button ("Replace");
                require (replace.hasKeyboardFocus (false), "opening press reached the replacement question");
                returnDelivery.deliveries = 0;
                replace.addKeyListener (&returnDelivery);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, key, other] {
                if (waitForQueuedSave (returnDelivery.deliveries == 0)) return;
                require (returnDelivery.deliveries > 0 && x.isDown (key), "autorepeat reached focused Replace");
                returnDelivery.deliveries = 0;
                x.tap (other);
                x.key (key, 0);
            });
            step ([this] {
                button ("Replace").removeKeyListener (&returnDelivery);
                require (returnDelivery.deliveries > 0, "overlap reached the focused button while the opener was held");
                saveCommandFence = fencePostedSaveCommands();
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, existing, priorBytes, counts, key] {
                if (waitForQueuedSave (! *saveCommandFence)) return;
                juce::MemoryBlock now;
                require (*saveCommandFence && ! x.isDown (key) && existing.loadFileAsData (now) && now == *priorBytes
                         && primary.captures == counts->first && primary.saves == counts->second
                         && primary.metadata == expectedMeta - 1,
                         "held, repeated and overlapping Returns cannot authorize the overwrite");
                require (button ("Replace").hasKeyboardFocus (false), "rejected keys kept Replace focused");
                x.tap (key);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, existing, priorBytes, counts] {
                if (waitForQueuedSave (primary.metadata < expectedMeta)) return;
                juce::MemoryBlock now;
                require (primary.metadata == expectedMeta && primary.captures == counts->first + 1
                         && primary.saves == counts->second + 1 && existing.loadFileAsData (now) && now != *priorBytes
                         && ! primary.proc->getPresets().isDirty()
                         && ! find<juce::Button> (primary.editor(), [] (auto& b) { return b.getButtonText() == "Replace"; }),
                         "fresh Return on Replace captured and committed once and closed the question");
            });
            const juce::String name = key == XK_Return ? "Held Return save" : "Held keypad Enter save";
            const auto file = anamorph::PresetManager::presetDirectory().getChildFile (name + ".anamorph");
            selectSave();
            step ([this, key] { x.key (key, 1); });
            step ([this, name] {
                auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "Save name field");
                heldSaveField = &field;
                returnDelivery.deliveries = 0;
                field.addKeyListener (&returnDelivery);
                field.setText (name);
                remember();
            });
            for (int i = 0; i < 4; ++i) step ([] {});
            step ([this, key] {
                require (returnDelivery.deliveries > 0, "Return control: autorepeat reached the newly opened name field");
                if (heldSaveField == nullptr)
                    throw std::runtime_error ("The held repeat fixture lost its Save field");
                heldSaveField->removeKeyListener (&returnDelivery);
                afterReleaseDelivery.deliveries = 0;
                heldSaveField->addKeyListener (&afterReleaseDelivery);
                x.key (key, 0);
                // A later native event witnesses dispatch of the release and
                // any repeat events queued ahead of it on the same peer.
                x.tap (XK_End);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, key] {
                if (waitForQueuedSave (afterReleaseDelivery.deliveries == 0)) return;
                require (afterReleaseDelivery.deliveries == 1 && ! x.isDown (key) && heldSaveField != nullptr,
                         "Return control: the focused field dispatched the native marker after the opening release");
                heldSaveField->removeKeyListener (&afterReleaseDelivery);
                saveCommandFence = fencePostedSaveCommands();
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this, key, file] {
                if (waitForQueuedSave (! *saveCommandFence)) return;
                require (*saveCommandFence, "Return control: both held-repeat Save boundaries completed before the fresh press");
                saveCommandFence.reset();
                if (file.existsAsFile() || heldSaveField == nullptr || ! heldSaveField->hasKeyboardFocus (false))
                    std::fprintf (stderr, "Held %lu field visible=%d focused=%d wrote=%d native_presses=%d\n", key,
                                  heldSaveField != nullptr && heldSaveField->isShowing(),
                                  heldSaveField != nullptr && heldSaveField->hasKeyboardFocus (false),
                                  file.existsAsFile(), returnDelivery.deliveries);
                require (! file.existsAsFile() && heldSaveField != nullptr && heldSaveField->hasKeyboardFocus (false),
                         "Return: holding the menu key does not submit the new Save name field");
                expectIdle ("Return: holding the menu key issues no Save command");
                expectedMeta = primary.metadata + 1;
                expectedSaveClicks = primary.events.saveClicks + 1;
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            tap (key);
            step ([this, file] {
                expectFreshSave (file, "Return: a fresh press after release saves exactly once");
            });
        }

        // Hold the native key long enough for X11 auto-repeat to start.
        step ([this] {
            auto& title = byId ("ghost");
            returnDelivery.deliveries = 0;
            title.addKeyListener (&returnDelivery);
            title.grabKeyboardFocus();
            remember();
            x.key (XK_Return, 1);
        });
        for (int i = 0; i < 5; ++i) step ([] {});
        step ([this] {
            x.key (XK_Return, 0);
            byId ("ghost").removeKeyListener (&returnDelivery);
            require (returnDelivery.deliveries > 1, "Return control: X11 autorepeat reached the focused action");
            expectIdle ("Return: holding Return on a focused action stays idle");
        });

        // A second peer can own an open popup, without changing the first.
        step ([this] { remember(); second = std::make_unique<NativeWindow>(); second->open (x); });
        step ([this] { second->editor().grabKeyboardFocus(); });
        tap (XK_Return);
        step ([this] {
            require (find<juce::HyperlinkButton> (second->editor(), [] (auto&) { return true; }) == nullptr,
                     "Return: other instance also stays idle after editor focus");
            auto* trigger = find<juce::Component> (second->editor(), [] (auto& c) { return c.getComponentID() == "presetname"; });
            require (trigger != nullptr, "Return control: second editor preset trigger");
            click (*trigger);
        });
        checkMenu();
        step ([this] { second.reset(); x.focus (primary.window); });
        afterMenu();
        step ([this] { expectIdle ("Return: destroying a live menu does not affect the first instance"); });
        step ([this] { primary.close(); primary.open (x); });
        step ([this] { primary.editor().grabKeyboardFocus(); });
        idle ("Return: reopening the editor does not reactivate a retained control", XK_KP_Enter);

        // Destroy the editor while a field is open. A fresh window for the
        // same processor must still be usable and must receive no old action.
        step ([this] {
            auto& knob = get<juce::Slider> ([] (auto& s) { return s.getTitle() == "Depth"; }, "Reopened Depth knob");
            auto* label = find<juce::Label> (knob, [] (auto&) { return true; });
            require (label != nullptr, "Return control: reopened numeric label");
            label->showEditor();
            require (label->getCurrentTextEditor() != nullptr, "Return control: closing with active text editor");
            primary.close();
            primary.open (x);
        });
        step ([this] { primary.editor().grabKeyboardFocus(); });
        idle ("Return: closing with an active text field leaves no stale edit");

        if (queuedHandoff)
        {
            step ([this] {
                queuedNoRepeat.emplace (x);
                require (queuedNoRepeat->original != -1 && x.setRepeatMode (AutoRepeatModeOff),
                         "Return control: disable private Xvfb repeat for deterministic queued physical pairs");
            });
            for (const auto openingKey : confirmKeys)
                for (const auto freshKey : confirmKeys)
                {
                    selectSave();
                    addQueuedSaveSteps (openingKey, freshKey);
                }
            const auto heldDialog = [this, selectSave, step] (unsigned long key, const char* name)
            {
                selectSave();
                step ([this, key] { x.key (key, 1); });
                step ([this, name] {
                    auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "Held Save name field");
                    heldSaveField = &field;
                    field.setText (name);
                    remember();
                    expectedMeta = primary.metadata + 1;
                    expectedSaveClicks = primary.events.saveClicks + 1;
                });
            };
            const auto savedOnce = [this, step] (const char* name)
            {
                step ([this, name, startDeadline = true]() mutable {
                    const auto file = anamorph::PresetManager::presetDirectory().getChildFile (juce::String (name) + ".anamorph");
                    if (startDeadline)
                    {
                        queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
                        startDeadline = false;
                    }
                    expectFreshSave (file, "Return control: deliberate confirmation writes one preset with one metadata update");
                });
            };

            heldDialog (XK_Return, "Overlapping Enter control");
            step ([this] {
                if (heldSaveField == nullptr)
                    throw std::runtime_error ("The overlapping Enter fixture lost its Save field");
                returnDelivery.deliveries = returnDelivery.releases = 0;
                heldSaveField->addKeyListener (&returnDelivery);
                x.key (XK_KP_Enter, 1);
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this] {
                if (waitForQueuedSave (returnDelivery.deliveries == 0)) return;
                require (returnDelivery.deliveries == 1 && x.isDown (XK_Return) && x.isDown (XK_KP_Enter)
                         && heldSaveField != nullptr && heldSaveField->hasKeyboardFocus (false),
                         "Return control: overlap reached the held dialog with both keys down");
                heldSaveField->removeKeyListener (&returnDelivery);
                saveCommandFence = fencePostedSaveCommands();
                queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
            });
            step ([this] {
                if (waitForQueuedSave (! *saveCommandFence)) return;
                if (! *saveCommandFence)
                    throw std::runtime_error ("Overlapping Enter Save commands did not finish before the deadline");
                expectIdle ("Return control: overlapping held keys do not submit the Save name");
                saveCommandFence.reset();
                x.key (XK_KP_Enter, 0);
                x.key (XK_Return, 0);
            });
            tap (XK_KP_Enter);
            savedOnce ("Overlapping Enter control");
            step ([this] { queuedNoRepeat.reset(); });

            heldDialog (XK_KP_Enter, "Focus handoff control");
            step ([this] {
                second = std::make_unique<NativeWindow>();
                second->open (x);
                second->window.setTopLeftPosition (950, 48);
                x.focus (second->window);
            });
            step ([this] {
                require (heldSaveField != nullptr && ! heldSaveField->hasKeyboardFocus (false),
                         "Return control: the Save field lost focus to the second editor");
                x.key (XK_KP_Enter, 0);
            });
            step ([this] {
                require (heldSaveField != nullptr, "Return control: the first Save field survives focus loss");
                x.focus (primary.window);
                click (*heldSaveField);
            });
            step ([this] {
                require (heldSaveField != nullptr && heldSaveField->hasKeyboardFocus (false) && second->metadata == 0,
                         "Return control: the first Save field regained focus without a second-instance operation");
                expectIdle ("Return control: focus restoration does not submit Save Preset");
            });
            tap (XK_KP_Enter);
            savedOnce ("Focus handoff control");
            step ([this] { second.reset(); });

            heldDialog (XK_Return, "Mouse Save control");
            clickName ("Save");
            savedOnce ("Mouse Save control");
            step ([this] { x.key (XK_Return, 0); });

            heldDialog (XK_KP_Enter, "Destroy held Save control");
            step ([this] {
                primary.close();
                x.key (XK_KP_Enter, 0);
                require (heldSaveField == nullptr && primary.metadata + 1 == expectedMeta,
                         "Return control: destruction releases the name field without saving");
                primary.open (x);
            });
            step ([this] {
                const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Destroy held Save control.anamorph");
                require (! file.existsAsFile() && find<juce::TextEditor> (primary.editor(), [] (auto&) { return true; }) == nullptr,
                         "Return control: reopen carries no old Save dialog or preset");
            });
        }
    }

    int queuedSaveClicks = 0;
    int queuedPresetFiles = 0;
    double queuedSaveDeadline = 0.0;
    std::shared_ptr<bool> saveCommandFence;

    bool waitForQueuedSave (bool pending)
    {
        if (! pending || juce::Time::getMillisecondCounterHiRes() >= queuedSaveDeadline)
            return false;
        --next;
        return true;
    }

    void addQueuedSaveSteps (unsigned long openingKey, unsigned long freshKey)
    {
        const auto name = "Queued Save " + juce::String (openingKey) + "-" + juce::String (freshKey);
        const auto file = anamorph::PresetManager::presetDirectory().getChildFile (name + ".anamorph");
        steps.emplace_back ([this, openingKey] {
            x.key (openingKey, 1);
            require (x.isDown (openingKey), "Return control: opening key is physically down on the X server");
        });
        steps.emplace_back ([this, name, file] {
            auto& field = get<juce::TextEditor> ([] (auto& f) { return f.hasKeyboardFocus (false); }, "Save name field");
            heldSaveField = &field;
            require (! modal() && ! file.existsAsFile(), "Return control: the opening press only opened the Save field");
            // Seed the fixture like the dialog. A queued text notification
            // from the seed can otherwise race the next native Space edit.
            field.setText (name, false);
            field.moveCaretToEnd();
            remember();
            queuedSaveClicks = primary.events.saveClicks;
            queuedPresetFiles = file.getParentDirectory().getNumberOfChildFiles (juce::File::findFiles, "*.anamorph");
            x.tap (XK_space);
        });
        steps.emplace_back ([this, name] {
            if (heldSaveField == nullptr || heldSaveField->getText() != name + " ")
                std::fprintf (stderr, "Expected a Space edit after %s. Field text=%s visible=%d focused=%d metadata=%d\n",
                              name.toRawUTF8(), heldSaveField != nullptr ? heldSaveField->getText().toRawUTF8() : "<destroyed>",
                              heldSaveField != nullptr && heldSaveField->isShowing(),
                              heldSaveField != nullptr && heldSaveField->hasKeyboardFocus (false), primary.metadata);
            require (heldSaveField != nullptr && heldSaveField->getText() == name + " ",
                     "Return control: Space inserts text while the opening key is held");
            x.tap (XK_BackSpace);
        });
        steps.emplace_back ([this, openingKey, freshKey, name] {
            require (heldSaveField != nullptr && heldSaveField->getText() == name && heldSaveField->hasKeyboardFocus (false),
                     "Return control: unrelated releases leave the focused name field usable");
            expectIdle ("Return control: editing the field while armed sends no Save command");
            returnDelivery.deliveries = returnDelivery.releases = 0;
            heldSaveField->addKeyListener (&returnDelivery);
            x.key (openingKey, 0);
            require (! x.isDown (openingKey), "Return control: the X server observed a genuine release");
            // Give the press a distinct server timestamp. Both events reach
            // the X server inside this message-thread callback, before JUCE
            // can dispatch either. Leave the fresh key physically down.
            x.key (freshKey, 1, 10);
            x.sync (x.display, 0);
            require (x.isDown (freshKey) && returnDelivery.releases == 0 && returnDelivery.deliveries == 0,
                     "Return control: fresh press reached the server before editor dispatch");
            queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
        });
        steps.emplace_back ([this, freshKey] {
            if (waitForQueuedSave (returnDelivery.releases <= 1 && returnDelivery.deliveries <= 1
                                   && (returnDelivery.releases == 0 || returnDelivery.deliveries == 0)))
                return;
            x.key (freshKey, 0);
            if (heldSaveField != nullptr) heldSaveField->removeKeyListener (&returnDelivery);
            require (returnDelivery.releases == 1 && returnDelivery.deliveries == 1,
                     "Return control: the queued physical release and fresh press reached the Save field");
            queuedSaveDeadline = juce::Time::getMillisecondCounterHiRes() + 2000.0;
        });
        steps.emplace_back ([this, openingKey, freshKey, name, file] {
            const auto [writes, gestures, clicks, loads, metadata, generation, slot, undo, redo] = before;
            const bool saved = file.existsAsFile();
            const int fileDelta = file.getParentDirectory().getNumberOfChildFiles (juce::File::findFiles, "*.anamorph")
                                - queuedPresetFiles;
            const int metadataDelta = primary.metadata - metadata;
            const int saveClicks = primary.events.saveClicks - queuedSaveClicks;
            const bool complete = saved && fileDelta == 1 && metadataDelta == 1 && saveClicks == 1
                               && primary.proc->getPresets().currentName() == name
                               && heldSaveField != nullptr && ! heldSaveField->isShowing();
            if (waitForQueuedSave (! complete && fileDelta <= 1 && metadataDelta <= 1 && saveClicks <= 1))
                return;
            std::printf ("queued_save opening=%s fresh=%s releases=%d presses=%d wrote=%d file_delta=%d metadata_delta=%d save_clicks=%d\n",
                         openingKey == XK_Return ? "Return" : "keypad Enter",
                         freshKey == XK_Return ? "Return" : "keypad Enter", returnDelivery.releases,
                         returnDelivery.deliveries, saved, fileDelta, metadataDelta, saveClicks);
            require (complete, "Return: queued confirmation saves the exact name once before the deadline");
            require (primary.events.writes == writes && primary.events.gestures == gestures
                     && primary.events.clicks - clicks == saveClicks && primary.loads == loads && primary.proc->getInternal().generation() == generation
                     && primary.proc->abActiveSlot() == slot && primary.proc->canUndo() == undo
                     && primary.proc->canRedo() == redo,
                     "Return: queued confirmation issues no unrelated action or parameter edit");
        });
    }
};

static void run (bool queuedHandoff = false)
{
    std::printf ("Editor Return and keypad Enter: native X11 routing\n");
    try { Fixture fixture (queuedHandoff); fixture.run(); }
    catch (const std::exception& e) { check (false, e.what()); }
}
} // namespace editor_return_key_tests
#endif
