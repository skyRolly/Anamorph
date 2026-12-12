#include "PluginProcessor.h"
#include "PluginEditor.h"

#include <cstdio>
#include <chrono>
#include <memory>
#include <optional>
#include <poll.h>
#include <stdexcept>
#include <string_view>
#include <vector>

static int failures = 0;
static void check (bool ok, const char* description)
{
    if (! ok)
    {
        ++failures;
        std::fprintf (stderr, "FAIL: %s\n", description);
    }
}

namespace anamorph::gui
{
struct ScopeVisualTestAccess
{
    static auto chip (const SpectrumImager& view, int i) { return view.numberChip (i); }
};
}

#include "../../tests/editor_return_key_tests.h"
#include <X11/Xlib.h>
#include <X11/XKBlib.h>
using namespace editor_return_key_tests;
constexpr int pressEvent = x11PressEvent;

class SplitRepeat final : private juce::Timer, private juce::KeyListener
{
public:
    SplitRepeat (unsigned long symbol, std::string_view mode, bool sharedKeycode)
        : keysym (symbol), abortHeld (mode == "--abort-held"), syntheticPress (mode == "--synthetic-press"),
          observeOrder (mode == "--observe-order" || mode == "--alternate-confirm"
                        || mode == "--mapping-refresh" || mode == "--no-keypad"),
          staleRepeat (mode == "--stale-repeat" || mode == "--queued-map-repeat"),
          remapRepeat (mode == "--queued-map-repeat"), alternate (mode == "--alternate-confirm"),
          heldAlias (mode == "--held-alias"),
          syntheticLookahead (mode == "--synthetic-lookahead"),
          queuedRemap (mode == "--queued-remap" || mode == "--queued-map-generation"),
          precedeWithMapping (mode == "--queued-map-generation"),
          refreshMapping (mode == "--mapping-refresh"), noKeypad (mode == "--no-keypad")
    {
        require (x.isPrivateDisplay(), "XTest requires scripts/run-x11-key-probe.py and its private Xvfb connection");
        host.open (x);
        const auto open = X11::symbol<decltype (XOpenDisplay)> (x.xlib, "XOpenDisplay");
        auto close = X11::symbol<decltype (XCloseDisplay)> (x.xlib, "XCloseDisplay");
        std::unique_ptr<Display, decltype (close)> candidate (open (nullptr), close);
        require (x.isPrivateDisplay (reinterpret_cast<X11::Display*> (candidate.get())),
                 "X11 observer must connect to the launcher-owned Xvfb");
        if (sharedKeycode)
            installSharedKeycode (candidate.get());
        if (heldAlias || queuedRemap)
            installAlias (candidate.get());
        if (syntheticLookahead)
        {
            lookaheadNoRepeat.emplace (x);
            require (lookaheadNoRepeat->original != -1 && x.setRepeatMode (AutoRepeatModeOff),
                     "disable private Xvfb repeat before the synthetic lookahead opens its field");
        }
        else if (! staleRepeat)
        {
            const auto getRate = X11::symbol<decltype (XkbGetAutoRepeatRate)> (x.xlib, "XkbGetAutoRepeatRate");
            const auto setRate = X11::symbol<decltype (XkbSetAutoRepeatRate)> (x.xlib, "XkbSetAutoRepeatRate");
            require (getRate (candidate.get(), XkbUseCoreKbd, &repeatDelay, &repeatInterval)
                     && setRate (candidate.get(), XkbUseCoreKbd, 30000, repeatInterval),
                     "keep native repeat outside the deterministic private replay");
        }
        observer = candidate.release();
    }

    ~SplitRepeat() override
    {
        if (field != nullptr) field->removeKeyListener (this);
        if (unrelatedKeyDown)
        {
            try { x.key (XK_F6, 0); }
            catch (const std::exception& error) { check (false, error.what()); }
        }
        if (openingKeyDown)
        {
            try
            {
                x.key (keysym, 0);
                const bool stillDown = x.isDown (keysym);
                std::printf ("opening_key_after_cleanup=%d\n", stillDown);
                check (! stillDown, "probe cleanup released its physical opening key");
            }
            catch (const std::exception& error) { check (false, error.what()); }
        }
        if (freshKeyDown)
        {
            try { x.key (freshKeyDown, 0); }
            catch (const std::exception& error) { check (false, error.what()); }
        }
        if (aliasDown)
        {
            try { aliasKey (false); }
            catch (const std::exception& error) { check (false, error.what()); }
        }
        if (observer != nullptr)
        {
            if (! staleRepeat && ! syntheticLookahead)
                check (X11::symbol<decltype (XkbSetAutoRepeatRate)> (x.xlib, "XkbSetAutoRepeatRate")
                           (observer, XkbUseCoreKbd, repeatDelay, repeatInterval),
                       "restore the private display's original repeat timings");
            X11::symbol<decltype (XCloseDisplay)> (x.xlib, "XCloseDisplay") (observer);
        }
    }

    void run()
    {
        startTimer (50);
        juce::MessageManager::getInstance()->runDispatchLoop();
    }

private:
    static void require (bool ok, const char* description)
    {
        if (! ok) throw std::runtime_error (description);
    }

    bool awaitDispatch (bool observed, const char* description)
    {
        if (observed)
        {
            dispatchWaits = 0;
            return true;
        }
        require (++dispatchWaits < 40, description);
        --step;
        return false;
    }

    bool awaitRejectedPress (const char* description)
    {
        if (rejectionFence == nullptr)
        {
            if (! awaitDispatch (presses > 0 && (! staleRepeat || releases >= 2), description)) return false;
            rejectionFence = fencePostedSaveCommands();
        }
        if (! awaitDispatch (*rejectionFence, "both posted Save commands drained before the deadline")) return false;
        rejectionFence.reset();
        return true;
    }

    bool savedExactlyOnce (const char* name) const
    {
        const auto file = anamorph::PresetManager::presetDirectory().getChildFile (juce::String (name) + ".anamorph");
        return file.existsAsFile() && host.proc->getPresets().currentName() == name && host.metadata == before + 1
            && saveInvocations == 1 && host.events.saveClicks == saveClicksBefore + 1
            && field != nullptr && ! field->isShowing();
    }

    void installSharedKeycode (Display* mappingDisplay)
    {
        const auto lookup = X11::symbol<decltype (XKeysymToKeycode)> (x.xlib, "XKeysymToKeycode");
        const auto code = lookup (mappingDisplay, XK_Return);
        const auto keypad = lookup (mappingDisplay, XK_KP_Enter);
        require (code >= 8 && keypad >= 8 && keypad != code, "initial private map has two physical keys");
        int width = 0;
        const auto get = X11::symbol<decltype (XGetKeyboardMapping)> (x.xlib, "XGetKeyboardMapping");
        const auto free = X11::symbol<decltype (XFree)> (x.xlib, "XFree");
        std::unique_ptr<KeySym, decltype (free)> previous (get (mappingDisplay, code, 1, &width), free);
        require (previous && width >= 2, "private map has space for both keysyms");
        std::vector<KeySym> symbols (static_cast<size_t> (width), NoSymbol);
        const auto change = X11::symbol<decltype (XChangeKeyboardMapping)> (x.xlib, "XChangeKeyboardMapping");
        symbols.front() = XK_F20;
        change (mappingDisplay, keypad, width, symbols.data(), 1);
        symbols[0] = XK_Return;
        symbols[1] = XK_KP_Enter;
        change (mappingDisplay, code, width, symbols.data(), 1);

        refreshMappings (mappingDisplay);
        for (auto* connection : { mappingDisplay, reinterpret_cast<Display*> (x.display) })
            require (lookup (connection, XK_Return) == code && lookup (connection, XK_KP_Enter) == code,
                     "both verified clients resolve Return and keypad Enter to one physical keycode");
        std::printf ("native_mapping return=%u keypad=%u shared_physical_key=1\n",
                     static_cast<unsigned int> (code), static_cast<unsigned int> (code));
    }

    void refreshMappings (Display* mappingDisplay)
    {
        const auto sync = X11::symbol<decltype (XSync)> (x.xlib, "XSync");
        const auto checkMapping = X11::symbol<decltype (XCheckTypedEvent)> (x.xlib, "XCheckTypedEvent");
        const auto refresh = X11::symbol<decltype (XRefreshKeyboardMapping)> (x.xlib, "XRefreshKeyboardMapping");
        sync (mappingDisplay, False);
        XEvent peerMapping {};
        for (auto* connection : { mappingDisplay, reinterpret_cast<Display*> (x.display) })
        {
            sync (connection, False);
            XEvent event {};
            while (checkMapping (connection, MappingNotify, &event))
            {
                refresh (&event.xmapping);
                if (connection == mappingDisplay)
                    peerMapping = event;
            }
        }
        require (peerMapping.type == MappingNotify, "private remapping notified the observer");
        const auto window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        peerMapping.xmapping.window = window;
        require (X11::symbol<decltype (XSendEvent)> (x.xlib, "XSendEvent") (
                     mappingDisplay, window, False, NoEventMask, &peerMapping) != 0, "peer mapping notification queued");
        sync (mappingDisplay, False);
    }

    void installAlias (Display* mappingDisplay)
    {
        const auto lookup = X11::symbol<decltype (XKeysymToKeycode)> (x.xlib, "XKeysymToKeycode");
        const auto primaryCode = lookup (mappingDisplay, keysym);
        int first = 0, last = 0;
        X11::symbol<decltype (XDisplayKeycodes)> (x.xlib, "XDisplayKeycodes") (mappingDisplay, &first, &last);
        require (first >= 8 && last > primaryCode && last <= 255, "private map contains a later physical key");
        aliasCode = static_cast<unsigned int> (last);
        int width = 0;
        const auto get = X11::symbol<decltype (XGetKeyboardMapping)> (x.xlib, "XGetKeyboardMapping");
        auto free = X11::symbol<decltype (XFree)> (x.xlib, "XFree");
        std::unique_ptr<KeySym, decltype (free)> previous (get (mappingDisplay, aliasCode, 1, &width), free);
        require (previous && width > 0, "private map returned the alias width");
        std::vector<KeySym> symbols (static_cast<size_t> (width), NoSymbol);
        symbols.front() = keysym;
        X11::symbol<decltype (XChangeKeyboardMapping)> (x.xlib, "XChangeKeyboardMapping")
            (mappingDisplay, static_cast<int> (aliasCode), width, symbols.data(), 1);
        refreshMappings (mappingDisplay);
        const auto level = X11::symbol<decltype (XkbKeycodeToKeysym)> (x.xlib, "XkbKeycodeToKeysym");
        require (level (mappingDisplay, primaryCode, 0, 0) == keysym
                 && level (mappingDisplay, static_cast<KeyCode> (aliasCode), 0, 0) == keysym,
                 "one confirmation symbol resolves from both physical keys");
        require (lookup (mappingDisplay, keysym) == primaryCode,
                 "the normal keysym lookup reports only the original key");
        std::printf ("duplicate_mapping primary=%u alias=%u\n", static_cast<unsigned int> (primaryCode), aliasCode);
    }

    void aliasKey (bool down)
    {
        require (x.keyEvent (x.display, aliasCode, down ? 1 : 0, 10) != 0, "alias XTest key injection");
        aliasDown = down;
        x.flush (x.display);
        char keys[32] {};
        require (x.queryKeys (x.display, keys) != 0, "read back the alias transition");
        const bool observed = (static_cast<unsigned char> (keys[aliasCode / 8]) & (1u << (aliasCode % 8))) != 0;
        require (observed == down, "private server observed the physical alias transition");
    }

    void retireAliasMapping()
    {
        int width = 0;
        const auto get = X11::symbol<decltype (XGetKeyboardMapping)> (x.xlib, "XGetKeyboardMapping");
        auto free = X11::symbol<decltype (XFree)> (x.xlib, "XFree");
        std::unique_ptr<KeySym, decltype (free)> previous (get (observer, aliasCode, 1, &width), free);
        require (previous && width > 0 && previous.get()[0] == keysym, "held alias still maps to confirmation");
        std::vector<KeySym> symbols (static_cast<size_t> (width), NoSymbol);
        symbols.front() = XK_F21;
        X11::symbol<decltype (XChangeKeyboardMapping)> (x.xlib, "XChangeKeyboardMapping")
            (observer, static_cast<int> (aliasCode), width, symbols.data(), 1);
        x.sync (reinterpret_cast<X11::Display*> (observer), False);
        std::unique_ptr<KeySym, decltype (free)> next (get (observer, aliasCode, 1, &width), free);
        char keys[32] {};
        require (next && next.get()[0] == XK_F21 && x.queryKeys (x.display, keys) != 0
                 && (static_cast<unsigned char> (keys[aliasCode / 8]) & (1u << (aliasCode % 8))) != 0,
                 "server retired the confirmation alias while the physical key is still held");
        std::printf ("queued_mapping earlier_notice=%d principal_down=%d alias_down=1 alias_retired=1\n",
                     precedeWithMapping, x.isDown (keysym));
    }

    bool keyStateChanged (bool isDown, juce::Component*) override
    {
        if (! isDown && releases++ == 0)
            physicalAtRelease = x.isDown (keysym);
        return false;
    }

    bool keyPressed (const juce::KeyPress& key, juce::Component*) override
    {
        if ((refreshMapping || noKeypad) && key.isKeyCode (juce::KeyPress::F20Key))
            remappedMarkerDelivered = true;
        if (observeOrder && field != nullptr)
            std::printf ("field_key code=%d char=%u modifiers=%d text_before=[%s]\n", key.getKeyCode(),
                         static_cast<unsigned int> (key.getTextCharacter()), key.getModifiers().getRawFlags(),
                         field->getText().toRawUTF8());
       #if defined (JUCE_ANAMORPH_ORDERED_X11_CONFIRMATION)
        if ((queuedRemap || syntheticLookahead) && key.isKeyCode (juce::KeyPress::returnKey))
        {
            observedConfirmation = key.getX11Confirmation();
            std::printf ("mapping_field_press ordinal=%d confirmation=%d\n", presses + 1,
                         static_cast<int> (observedConfirmation));
        }
       #endif
        if (key.isKeyCode (juce::KeyPress::returnKey) && presses++ == 0)
            physicalAtPress = x.isDown (keysym);
        else if (observeOrder && (key.getTextCharacter() == ' ' || key.getTextCharacter() == 'x'))
            deliveredText += juce::String::charToString (key.getTextCharacter());
        return false;
    }

    void sendRepeatEvent (int kind, Time timestamp = 1)
    {
        // Split the two legacy repeat notifications at a dispatch boundary.
        // These are test-owned messages. The underlying XTest key stays down.
        XEvent event {};
        event.xkey.type = kind;
        event.xkey.display = observer;
        event.xkey.window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        event.xkey.root = X11::symbol<decltype (XDefaultRootWindow)> (x.xlib, "XDefaultRootWindow") (observer);
        event.xkey.time = timestamp;
        event.xkey.keycode = x.translate (x.display, keysym);
        event.xkey.same_screen = True;
        const long mask = kind == KeyRelease ? KeyReleaseMask : KeyPressMask;
        require (X11::symbol<decltype (XSendEvent)> (x.xlib, "XSendEvent") (
                     observer, event.xkey.window, False, mask, &event) != 0, "synthetic event queued");
        X11::symbol<decltype (XSync)> (x.xlib, "XSync") (observer, False);
    }

    void queueSyntheticLookahead()
    {
        const auto window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        const auto select = X11::symbol<decltype (XSelectInput)> (x.xlib, "XSelectInput");
        const auto next = X11::symbol<decltype (XCheckWindowEvent)> (x.xlib, "XCheckWindowEvent");
        select (observer, window, KeyReleaseMask | KeyPressMask);
        x.sync (observer, False);
        x.key (keysym, 0);
        require (! x.isDown (keysym), "lookahead begins with a genuine physical release");
        openingKeyDown = false;
        x.sync (observer, False);
        XEvent release {};
        require (next (observer, window, KeyReleaseMask, &release) && release.type == KeyRelease
                 && ! release.xkey.send_event && release.xkey.keycode == x.translate (x.display, keysym)
                 && release.xkey.time != 0, "observer witnessed the genuine release on the product peer");
        sendRepeatEvent (pressEvent, release.xkey.time);
        XEvent lookahead {};
        require (next (observer, window, KeyPressMask, &lookahead) && lookahead.type == pressEvent
                 && lookahead.xkey.send_event && lookahead.xkey.keycode == release.xkey.keycode
                 && lookahead.xkey.time == release.xkey.time && presses == 0,
                 "synthetic press matches genuine release key and time before product dispatch");
        std::printf ("synthetic_lookahead window=%lu keycode=%u release_serial=%lu release_send_event=%d "
                     "press_serial=%lu press_send_event=%d time=%lu\n",
                     window, release.xkey.keycode, release.xkey.serial, release.xkey.send_event,
                     lookahead.xkey.serial, lookahead.xkey.send_event, release.xkey.time);
    }

    void observeNativeQueue()
    {
        Bool supported = False;
        require (X11::symbol<decltype (XkbSetDetectableAutoRepeat)> (x.xlib, "XkbSetDetectableAutoRepeat")
                     (observer, True, &supported) && supported, "observer-local detectable repeat");
        const auto window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        X11::symbol<decltype (XSelectInput)> (x.xlib, "XSelectInput") (observer, window, KeyPressMask | KeyReleaseMask);
        const auto sync = X11::symbol<decltype (XSync)> (x.xlib, "XSync");
        sync (observer, False);

        field->moveCaretToEnd();
        x.tap (XK_space);
        x.tap (XK_x);
        x.key (keysym, 0);
        require (! x.isDown (keysym), "physical release before fresh press");
        openingKeyDown = false;
        freshKeyDown = alternate ? (keysym == XK_Return ? XK_KP_Enter : XK_Return) : keysym;
        x.key (freshKeyDown, 1, 10);
        require (x.isDown (freshKeyDown), "fresh press before message-thread dispatch");
        sync (observer, False);

        const auto nextKey = X11::symbol<decltype (XCheckMaskEvent)> (x.xlib, "XCheckMaskEvent");
        const auto space = x.translate (x.display, XK_space);
        const auto letter = x.translate (x.display, XK_x);
        const auto openKeycode = x.translate (x.display, keysym);
        const auto freshKeycode = x.translate (x.display, freshKeyDown);
        const int kinds[] { pressEvent, KeyRelease, pressEvent, KeyRelease, KeyRelease, pressEvent };
        const unsigned int codes[] { space, space, letter, letter, openKeycode, freshKeycode };
        for (int i = 0; i < 6; ++i)
        {
            XEvent event {};
            require (nextKey (observer, KeyPressMask | KeyReleaseMask, &event) != 0,
                     "observer received the native key event");
            require (event.type == kinds[i] && event.xkey.keycode == codes[i] && ! event.xkey.send_event,
                     "window-scoped observer received authentic ordered key transitions");
        }
        require (field->getText() == "Split repeat", "native observer is ahead of the preceding text edit");
        std::puts ("observer=space-down,space-up,letter-down,letter-up,confirm-up,confirm-down field_edit_dispatched=0");
    }

    unsigned int changePrivateMapping()
    {
        auto lookup = X11::symbol<decltype (XKeysymToKeycode)> (x.xlib, "XKeysymToKeycode");
        const auto code = lookup (observer, noKeypad ? XK_KP_Enter : XK_F6);
        require (code >= 8, "initial keycode exists before the disposable remapping");
        int symbolsPerKey = 0;
        const auto get = X11::symbol<decltype (XGetKeyboardMapping)> (x.xlib, "XGetKeyboardMapping");
        auto free = X11::symbol<decltype (XFree)> (x.xlib, "XFree");
        std::unique_ptr<KeySym, decltype (free)> previous (get (observer, code, 1, &symbolsPerKey), free);
        require (previous && symbolsPerKey > 0, "private server returned its key map");
        std::vector<KeySym> symbols (static_cast<size_t> (symbolsPerKey), NoSymbol);
        symbols.front() = XK_F20;
        X11::symbol<decltype (XChangeKeyboardMapping)> (x.xlib, "XChangeKeyboardMapping")
            (observer, code, symbolsPerKey, symbols.data(), 1);
        X11::symbol<decltype (XSync)> (x.xlib, "XSync") (observer, False);
        XEvent mapping {};
        require (X11::symbol<decltype (XCheckTypedEvent)> (x.xlib, "XCheckTypedEvent") (
                     observer, MappingNotify, &mapping) != 0, "observer received the native mapping notification");
        X11::symbol<decltype (XRefreshKeyboardMapping)> (x.xlib, "XRefreshKeyboardMapping") (&mapping.xmapping);
        require (lookup (observer, XK_F20) == code, "server installed the requested remapping");
        if (noKeypad)
            require (lookup (observer, XK_KP_Enter) == 0, "no keypad Enter remains mapped");
        // Exercise JUCE's window-routed MappingNotify handler as well. The
        // server-wide notification can have no window and bypass that route.
        const auto window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        mapping.xmapping.window = window;
        require (X11::symbol<decltype (XSendEvent)> (x.xlib, "XSendEvent") (
                     observer, window, False, NoEventMask, &mapping) != 0, "peer mapping notification queued");
        X11::symbol<decltype (XSync)> (x.xlib, "XSync") (observer, False);
        std::puts (noKeypad ? "native_mapping keypad_absent=1" : "native_mapping unrelated_key_changed=1");
        return code;
    }

    void queueStaleRepeat()
    {
        const auto window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        X11::symbol<decltype (XSelectInput)> (x.xlib, "XSelectInput") (observer, window, KeyPressMask | KeyReleaseMask);
        X11::symbol<decltype (XSync)> (x.xlib, "XSync") (observer, False);
        const auto pending = X11::symbol<decltype (XPending)> (x.xlib, "XPending");
        const auto next = X11::symbol<decltype (XNextEvent)> (x.xlib, "XNextEvent");
        const auto connection = X11::symbol<decltype (XConnectionNumber)> (x.xlib, "XConnectionNumber");
        const auto unrelated = x.translate (x.display, XK_F6);
        const auto confirm = x.translate (x.display, keysym);
        field->moveCaretToEnd();
        // Releasing a different already-held key preserves the server's repeat
        // source. Pressing a new character here would retarget that source.
        x.key (XK_F6, 0);
        unrelatedKeyDown = false;
        bool unrelatedReleased = false;
        Time repeatRelease = 0;
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds (3);
        while (std::chrono::steady_clock::now() < deadline)
        {
            if (pending (observer) == 0)
            {
                pollfd source { connection (observer), POLLIN, 0 };
                require (poll (&source, 1, 100) >= 0, "wait for actual server repeat");
                continue;
            }

            XEvent event {};
            next (observer, &event);
            if (event.xkey.send_event || (event.type != KeyRelease && event.type != pressEvent))
                continue;
            if (event.type == KeyRelease && event.xkey.keycode == unrelated)
                unrelatedReleased = true;
            if (! unrelatedReleased || event.xkey.keycode != confirm)
                continue;
            if (event.type == KeyRelease)
                repeatRelease = event.xkey.time;
            else if (repeatRelease != 0 && repeatRelease == event.xkey.time)
            {
                require (x.isDown (keysym), "original key is physically held when Xvfb repeats it");
                x.key (keysym, 0);
                require (! x.isDown (keysym), "server released the opener before JUCE could dispatch");
                openingKeyDown = false;
                require (field->getText() == "Split repeat", "queued text has not dispatched yet");
                std::puts ("observer=unrelated-up,legacy-repeat-pair,opener-now-up");
                return;
            }
        }
        require (false, "actual legacy repeat followed the unrelated release within the controlled dispatch window");
    }

    void timerCallback() override
    {
        try
        {
            switch (step++)
            {
                case 0:
                {
                    auto* preset = find<juce::Component> (host.editor(), [] (auto& c) { return c.getComponentID() == "presetname"; });
                    require (preset != nullptr, "Preset trigger");
                    x.click (preset->getScreenBounds().getCentre());
                    return;
                }
                case 1:
                    if (! awaitDispatch (juce::Component::getNumCurrentlyModalComponents() == 1, "real Preset menu opened"))
                        return;
                    for (int i = 0; i <= host.proc->getPresets().entries().size(); ++i) x.tap (XK_Down);
                    return;
                case 2:
                    if (queuedRemap)
                    {
                        aliasKey (true);
                        return;
                    }
                    if (staleRepeat)
                    {
                        x.key (XK_F6, 1);
                        unrelatedKeyDown = true;
                    }
                    x.key (keysym, 1);
                    openingKeyDown = true;
                    require (x.isDown (keysym), "opening key physically held");
                    if (abortHeld) throw std::runtime_error ("controlled failure with the opening key physically held");
                    return;
                case 3:
                {
                    field = find<juce::TextEditor> (host.editor(), [] (auto& f) { return f.hasKeyboardFocus (false); });
                    if (! awaitDispatch (field != nullptr, "Save name field acquired focus"))
                        return;
                    // Match the dialog's non-notifying initialization. A
                    // queued Value update from the test seed can replay it.
                    field->setText ("Split repeat", false);
                    field->addKeyListener (this);
                    before = host.metadata;
                    saveClicksBefore = host.events.saveClicks;
                    auto* save = find<juce::TextButton> (host.editor(), [] (auto& button)
                    {
                        return button.getButtonText() == "Save";
                    });
                    require (save != nullptr && save->onClick, "Save action exists before the key is delivered");
                    save->onClick = [this, submit = save->onClick]
                    {
                        ++saveInvocations;
                        if ((observeOrder || queuedRemap) && field != nullptr)
                            std::printf ("save_action text=[%s]\n", field->getText().toRawUTF8());
                        submit();
                    };
                    if (refreshMapping || noKeypad)
                    {
                        const auto marker = changePrivateMapping();
                        require (x.keyEvent (x.display, marker, 1, 0) != 0
                                 && x.keyEvent (x.display, marker, 0, 0) != 0,
                                 "private server queued the remapped F20 marker");
                        x.sync (x.display, False);
                        return;
                    }
                    if (queuedRemap)
                    {
                        if (precedeWithMapping)
                            changePrivateMapping();
                        require (! x.isDown (keysym), "principal is initially released");
                        x.key (keysym, 1, 10);
                        openingKeyDown = true;
                        require (x.isDown (keysym), "server queued the principal before retiring the held alias");
                        retireAliasMapping();
                    }
                    else if (observeOrder)
                        observeNativeQueue();
                    else if (staleRepeat)
                    {
                        queueStaleRepeat();
                        if (remapRepeat)
                            changePrivateMapping();
                    }
                    else if (heldAlias)
                        aliasKey (true);
                    else if (syntheticLookahead)
                        queueSyntheticLookahead();
                    else if (syntheticPress)
                    {
                        x.key (keysym, 0);
                        require (! x.isDown (keysym), "server confirmed the genuine physical release");
                    }
                    else
                        sendRepeatEvent (KeyRelease);
                    return;
                }
                case 4:
                    if (queuedRemap)
                    {
                        if (! awaitRejectedPress ("queued principal reached the focused editor"))
                            return;
                        const auto path = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph");
                        std::printf ("queued_mapping handled=%d saves=%d file=%d metadata_delta=%d\n",
                                     presses, saveInvocations, path.existsAsFile(), host.metadata - before);
                        require (presses == 1 && saveInvocations == 0 && ! path.existsAsFile()
                                 && host.metadata == before && host.events.saveClicks == saveClicksBefore
                                 && field != nullptr && field->hasKeyboardFocus (false),
                                 "the queued press cannot confirm using a later keyboard map");
                        releasesBeforeRemap = releases;
                        aliasKey (false);
                        x.key (keysym, 0);
                        require (! x.isDown (keysym), "server released the principal under the new map");
                        openingKeyDown = false;
                        return;
                    }
                    if (staleRepeat)
                    {
                        x.sync (x.display, False);
                        return;
                    }
                    if (observeOrder)
                    {
                        if (refreshMapping || noKeypad)
                        {
                            if (! awaitDispatch (remappedMarkerDelivered, "mapped F20 reached the focused editor"))
                                return;
                            std::puts ("native_mapping editor_received_f20=1");
                            observeNativeQueue();
                        }
                        return;
                    }
                    if (heldAlias)
                    {
                        if (! awaitRejectedPress ("held other physical alias reached the focused editor"))
                            return;
                        std::printf ("duplicate_overlap presses=%d saves=%d metadata_delta=%d\n",
                                     presses, saveInvocations, host.metadata - before);
                        require (x.isDown (keysym) && aliasDown && presses == 1 && saveInvocations == 0
                                 && host.metadata == before && host.events.saveClicks == saveClicksBefore
                                 && ! anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile()
                                 && field != nullptr && field->hasKeyboardFocus (false),
                                 "the second physical alias press must not save while the opener is held");
                        aliasKey (false);
                        x.key (keysym, 0);
                        require (! x.isDown (keysym), "server released both confirmation identities");
                        openingKeyDown = false;
                        x.tap (XK_space);
                        x.tap (XK_x);
                        aliasKey (true);
                        return;
                    }
                    if (syntheticLookahead)
                        return;
                    if (syntheticPress)
                    {
                        sendRepeatEvent (pressEvent);
                        return;
                    }
                    require (releases == 1 && presses == 0 && physicalAtRelease,
                             "release reached field before paired press, with key physically held");
                    sendRepeatEvent (pressEvent);
                    return;
                case 5:
                {
                    if (queuedRemap)
                    {
                        require (field != nullptr, "field survived the rejected mapping interval");
                        if (! awaitDispatch (releases > releasesBeforeRemap, "editor observed a release under the new map"))
                            return;
                        field->moveCaretToEnd();
                        x.tap (XK_space);
                        x.tap (XK_x);
                        x.key (keysym, 1, 10);
                        freshKeyDown = keysym;
                        require (x.isDown (keysym), "server delivered a distinct fresh press under the new map");
                        return;
                    }
                    if (heldAlias)
                    {
                        if (! awaitDispatch (savedExactlyOnce ("Split repeat x"), "fresh alias saved once before the deadline"))
                            return;
                        const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat x.anamorph");
                        std::printf ("duplicate_fresh exact_file=%d saves=%d metadata_delta=%d\n",
                                     file.existsAsFile(), saveInvocations, host.metadata - before);
                        check (file.existsAsFile() && saveInvocations == 1 && host.metadata == before + 1,
                               "a separate physical alias press saves the dispatched text once after both releases");
                        break;
                    }
                    if (observeOrder)
                    {
                        if (! awaitDispatch (savedExactlyOnce ("Split repeat x"), "fresh ordered key saved once before the deadline"))
                            return;
                        const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat x.anamorph");
                        const bool correct = file.existsAsFile() && host.proc->getPresets().currentName() == "Split repeat x";
                        std::printf ("ordered_edit wrote_exact_name=%d presses=%d saves=%d metadata_delta=%d name=%s field_keys=[%s]\n",
                                     correct, presses, saveInvocations, host.metadata - before,
                                     host.proc->getPresets().currentName().toRawUTF8(), deliveredText.toRawUTF8());
                        check (correct && presses == 1 && host.metadata == before + 1
                               && saveInvocations == 1
                               && ! anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile(),
                               "one fresh confirmation saves the preceding dispatched edits");
                        break;
                    }
                    if (! awaitRejectedPress ("rejected key reached the editor before the deadline"))
                        return;
                    if (staleRepeat)
                    {
                        const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph");
                        const auto text = field != nullptr ? field->getText() : juce::String {};
                        std::printf ("stale_repeat releases=%d presses=%d key_down=%d file=%d metadata_delta=%d text=%s\n",
                                     releases, presses, x.isDown (keysym), file.existsAsFile(), host.metadata - before,
                                     text.toRawUTF8());
                        check (releases >= 2 && presses >= 1 && ! physicalAtRelease && ! physicalAtPress,
                               "an earlier unrelated release and native repeat reached the field after the opener was up");
                        check (! file.existsAsFile() && host.metadata == before && host.events.saveClicks == saveClicksBefore
                                   && saveInvocations == 0
                                   && field != nullptr
                                   && field->hasKeyboardFocus (false) && text == "Split repeat",
                               "queued repeat must preserve the preceding edit without saving");
                        break;
                    }
                    const bool saved = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile();
                    if (syntheticPress || syntheticLookahead)
                    {
                        require (presses == 1 && ! saved && before == host.metadata
                                 && host.events.saveClicks == saveClicksBefore
                                 && saveInvocations == 0
                                 && field != nullptr && field->hasKeyboardFocus (false),
                                 "a synthetic press cannot authorize keyboard Save after a genuine release");
                        if (syntheticLookahead)
                        {
                           #if defined (JUCE_ANAMORPH_ORDERED_X11_CONFIRMATION)
                            require (observedConfirmation == juce::KeyPress::X11Confirmation::indeterminate,
                                     "the focused field observed the matched synthetic press as indeterminate");
                           #endif
                            field->moveCaretToEnd();
                            x.tap (XK_space);
                            x.tap (XK_x);
                            x.key (keysym, 1, 10);
                            freshKeyDown = keysym;
                            require (x.isDown (keysym), "distinct fresh press is physically down after the synthetic lookahead");
                            return;
                        }
                        auto* save = find<juce::TextButton> (host.editor(), [] (auto& button)
                        {
                            return button.getButtonText() == "Save";
                        });
                        require (save != nullptr, "Save button remains available");
                        x.click (save->getScreenBounds().getCentre());
                        return;
                    }
                    require (presses == 1 && physicalAtPress, "paired press reached the same field while key stayed held");
                    std::printf ("split_repeat release_delivered=%d press_delivered=%d down_at_release=%d down_at_press=%d wrote=%d metadata_delta=%d\n",
                                 releases, presses, physicalAtRelease, physicalAtPress, saved, host.metadata - before);
                    check (! saved && host.metadata == before && host.events.saveClicks == saveClicksBefore
                           && saveInvocations == 0
                           && field != nullptr && field->hasKeyboardFocus (false),
                           "a separated repeat pair must leave the Save field open without writing a preset");
                    break;
                }
                case 6:
                    if (queuedRemap || syntheticLookahead)
                    {
                        if (! awaitDispatch (savedExactlyOnce ("Split repeat x"), "fresh confirmation saved once before the deadline"))
                            return;
                        const auto path = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat x.anamorph");
                        std::printf ("fresh_mapping presses=%d saves=%d exact_file=%d metadata_delta=%d\n",
                                     presses, saveInvocations, path.existsAsFile(), host.metadata - before);
                        check (presses == 2 && host.metadata == before + 1 && saveInvocations == 1 && path.existsAsFile()
                               && host.proc->getPresets().currentName() == "Split repeat x",
                               "one fresh press saves the dispatched text exactly once");
                    }
                    else
                    {
                        if (! awaitDispatch (savedExactlyOnce ("Split repeat"), "mouse Save completed before the deadline"))
                            return;
                        check (host.metadata == before + 1 && saveInvocations == 1
                               && anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile(),
                               "mouse Save succeeds exactly once after rejecting a synthetic press");
                    }
                    break;
            }
        }
        catch (const std::runtime_error& e) { check (false, e.what()); }
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }

    X11 x;
    std::optional<ScopedNoRepeat> lookaheadNoRepeat;
    NativeWindow host;
    Display* observer = nullptr;
    juce::Component::SafePointer<juce::TextEditor> field;
    std::shared_ptr<bool> rejectionFence;
    const unsigned long keysym;
    juce::String deliveredText;
    const bool abortHeld, syntheticPress, observeOrder, staleRepeat, remapRepeat, alternate, heldAlias,
               syntheticLookahead, queuedRemap,
               precedeWithMapping, refreshMapping, noKeypad;
    unsigned int aliasCode = 0, repeatDelay = 0, repeatInterval = 0;
    bool aliasDown = false, remappedMarkerDelivered = false;
    unsigned long freshKeyDown = 0;
    int step = 0, releases = 0, presses = 0, before = 0, saveClicksBefore = 0, saveInvocations = 0;
    int dispatchWaits = 0, releasesBeforeRemap = 0;
    bool physicalAtRelease = false, physicalAtPress = false, openingKeyDown = false, unrelatedKeyDown = false;
   #if defined (JUCE_ANAMORPH_ORDERED_X11_CONFIRMATION)
    juce::KeyPress::X11Confirmation observedConfirmation = juce::KeyPress::X11Confirmation::indeterminate;
   #endif
};

int main (int argc, char** argv)
{
    const bool sharedKeycode = argc >= 3 && std::string_view (argv[argc - 1]) == "--shared-keycode";
    argc -= sharedKeycode ? 1 : 0;
    if (argc < 2 || argc > 3) return 2;
    const std::string_view key = argv[1];
    const std::string_view mode = argc == 3 ? argv[2] : "";
    if (key != "return" && key != "keypad") return 2;
    if (argc == 3 && mode != "--abort-held" && mode != "--synthetic-press" && mode != "--observe-order"
        && mode != "--stale-repeat" && mode != "--alternate-confirm" && mode != "--mapping-refresh"
        && mode != "--no-keypad" && mode != "--held-alias" && mode != "--queued-remap"
        && mode != "--queued-map-generation" && mode != "--queued-map-repeat" && mode != "--synthetic-lookahead") return 2;
    if ((mode == "--no-keypad" && key != "return")
        || (sharedKeycode && (mode == "--no-keypad" || mode == "--held-alias" || mode == "--alternate-confirm"
                              || mode == "--queued-remap" || mode == "--queued-map-generation"))) return 2;
    juce::ScopedJuceInitialiser_GUI gui;
    juce::TemporaryFile folder;
    if (! folder.getFile().createDirectory().wasOk()) return 2;
    anamorph::PresetManager::setTestPresetDirectory (folder.getFile());
    try { SplitRepeat probe (key == "return" ? XK_Return : XK_KP_Enter, mode, sharedKeycode); probe.run(); }
    catch (const std::runtime_error& e) { check (false, e.what()); }
    folder.getFile().deleteRecursively();
    return failures == 0 ? 0 : 1;
}
