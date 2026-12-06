#include "PluginProcessor.h"
#include "PluginEditor.h"

#include <cstdio>
#include <chrono>
#include <memory>
#include <poll.h>
#include <stdexcept>
#include <string_view>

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
constexpr int pressEvent = KeyPress;
#undef KeyPress

using namespace editor_return_key_tests;

class SplitRepeat final : private juce::Timer, private juce::KeyListener
{
public:
    SplitRepeat (unsigned long symbol, std::string_view mode)
        : keysym (symbol), abortHeld (mode == "--abort-held"), unknownState (mode == "--unknown-state"),
          observeOrder (mode == "--observe-order" || mode == "--alternate-confirm"),
          staleRepeat (mode == "--stale-repeat"), alternate (mode == "--alternate-confirm")
    {
        require (x.isPrivateDisplay(), "XTest requires scripts/run-x11-key-probe.py and its private Xvfb connection");
        host.open (x);
        const auto open = X11::symbol<decltype (XOpenDisplay)> (x.xlib, "XOpenDisplay");
        auto close = X11::symbol<decltype (XCloseDisplay)> (x.xlib, "XCloseDisplay");
        std::unique_ptr<Display, decltype (close)> candidate (open (nullptr), close);
        require (x.isPrivateDisplay (reinterpret_cast<X11::Display*> (candidate.get())),
                 "X11 observer must connect to the launcher-owned Xvfb");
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
        if (observer != nullptr) X11::symbol<decltype (XCloseDisplay)> (x.xlib, "XCloseDisplay") (observer);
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

    bool keyStateChanged (bool isDown, juce::Component*) override
    {
        if (! isDown && releases++ == 0)
            physicalAtRelease = x.isDown (keysym);
        return false;
    }

    bool keyPressed (const juce::KeyPress& key, juce::Component*) override
    {
        if (key.isKeyCode (juce::KeyPress::returnKey) && presses++ == 0)
            physicalAtPress = x.isDown (keysym);
        else if (observeOrder && (key.getTextCharacter() == ' ' || key.getTextCharacter() == 'x'))
            deliveredText += juce::String::charToString (key.getTextCharacter());
        return false;
    }

    void sendRepeatEvent (int kind)
    {
        // Split the two legacy repeat notifications at a dispatch boundary.
        // These are test-owned messages. The underlying XTest key stays down.
        XEvent event {};
        event.xkey.type = kind;
        event.xkey.display = observer;
        event.xkey.window = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        event.xkey.root = X11::symbol<decltype (XDefaultRootWindow)> (x.xlib, "XDefaultRootWindow") (observer);
        event.xkey.time = 1;
        event.xkey.keycode = x.translate (x.display, keysym);
        event.xkey.same_screen = True;
        const long mask = kind == KeyRelease ? KeyReleaseMask : KeyPressMask;
        require (X11::symbol<decltype (XSendEvent)> (x.xlib, "XSendEvent") (
                     observer, event.xkey.window, False, mask, &event) != 0, "synthetic event queued");
        X11::symbol<decltype (XSync)> (x.xlib, "XSync") (observer, False);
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

        const auto pending = X11::symbol<decltype (XPending)> (x.xlib, "XPending");
        const auto next = X11::symbol<decltype (XNextEvent)> (x.xlib, "XNextEvent");
        const auto space = x.translate (x.display, XK_space);
        const auto letter = x.translate (x.display, XK_x);
        const auto openKeycode = x.translate (x.display, keysym);
        const auto freshKeycode = x.translate (x.display, freshKeyDown);
        const int kinds[] { pressEvent, KeyRelease, pressEvent, KeyRelease, KeyRelease, pressEvent };
        const unsigned int codes[] { space, space, letter, letter, openKeycode, freshKeycode };
        for (int i = 0; i < 6; ++i)
        {
            XEvent event {};
            require (pending (observer) > 0, "observer received the native event");
            next (observer, &event);
            require (event.type == kinds[i] && event.xkey.keycode == codes[i] && ! event.xkey.send_event,
                     "window-scoped observer received authentic ordered key transitions");
        }
        require (field->getText() == "Split repeat", "native observer is ahead of the preceding text edit");
        std::puts ("observer=space-down,space-up,letter-down,letter-up,confirm-up,confirm-down field_edit_dispatched=0");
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
                    require (juce::Component::getNumCurrentlyModalComponents() == 1, "real Preset menu opened");
                    for (int i = 0; i <= host.proc->getPresets().entries().size(); ++i) x.tap (XK_Down);
                    return;
                case 2:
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
                    field = find<juce::TextEditor> (host.editor(), [] (auto& f) { return f.hasKeyboardFocus (false); });
                    require (field != nullptr, "Save name field acquired focus");
                    field->setText ("Split repeat");
                    field->addKeyListener (this);
                    before = host.metadata;
                    if (observeOrder)
                        observeNativeQueue();
                    else if (staleRepeat)
                        queueStaleRepeat();
                    else if (unknownState)
                    {
                        x.key (keysym, 0);
                        require (! x.isDown (keysym), "server confirmed the genuine physical release");
                    }
                    else
                        sendRepeatEvent (KeyRelease);
                    return;
                case 4:
                    if (staleRepeat)
                    {
                        x.sync (x.display, False);
                        return;
                    }
                    if (observeOrder)
                    {
                        return;
                    }
                    if (unknownState)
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
                    if (observeOrder)
                    {
                        const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat x.anamorph");
                        const bool correct = file.existsAsFile() && host.proc->getPresets().currentName() == "Split repeat x";
                        std::printf ("ordered_edit wrote_exact_name=%d presses=%d metadata_delta=%d name=%s field_keys=[%s]\n",
                                     correct, presses, host.metadata - before,
                                     host.proc->getPresets().currentName().toRawUTF8(), deliveredText.toRawUTF8());
                        check (correct && presses == 1 && host.metadata == before + 1
                               && ! anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile(),
                               "one fresh confirmation saves the preceding dispatched edits");
                        break;
                    }
                    if (staleRepeat)
                    {
                        const auto file = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph");
                        const auto text = field != nullptr ? field->getText() : juce::String {};
                        std::printf ("stale_repeat releases=%d presses=%d key_down=%d file=%d metadata_delta=%d text=%s\n",
                                     releases, presses, x.isDown (keysym), file.existsAsFile(), host.metadata - before,
                                     text.toRawUTF8());
                        check (releases >= 2 && presses >= 1 && ! physicalAtRelease && ! physicalAtPress,
                               "an earlier unrelated release and native repeat reached the field after the opener was up");
                        check (! file.existsAsFile() && host.metadata == before && field != nullptr
                                   && field->hasKeyboardFocus (false) && text == "Split repeat",
                               "queued repeat must preserve the preceding edit without saving");
                        break;
                    }
                    const bool saved = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile();
                    if (unknownState)
                    {
                        require (presses == 1 && ! saved && before == host.metadata
                                 && field != nullptr && field->hasKeyboardFocus (false),
                                 "indeterminate state did not prove release or authorize keyboard Save");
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
                    check (! saved && host.metadata == before && field != nullptr && field->hasKeyboardFocus (false),
                           "a separated repeat pair must leave the Save field open without writing a preset");
                    break;
                }
                case 6:
                    check (host.metadata == before + 1
                           && anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile(),
                           "mouse Save succeeds exactly once with unavailable state");
                    break;
            }
        }
        catch (const std::runtime_error& e) { check (false, e.what()); }
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }

    X11 x;
    NativeWindow host;
    Display* observer = nullptr;
    juce::Component::SafePointer<juce::TextEditor> field;
    const unsigned long keysym;
    juce::String deliveredText;
    const bool abortHeld, unknownState, observeOrder, staleRepeat, alternate;
    unsigned long freshKeyDown = 0;
    int step = 0, releases = 0, presses = 0, before = 0;
    bool physicalAtRelease = false, physicalAtPress = false, openingKeyDown = false, unrelatedKeyDown = false;
};

int main (int argc, char** argv)
{
    if (argc < 2 || argc > 3) return 2;
    const std::string_view key = argv[1];
    const std::string_view mode = argc == 3 ? argv[2] : "";
    if (key != "return" && key != "keypad") return 2;
    if (argc == 3 && mode != "--abort-held" && mode != "--unknown-state" && mode != "--observe-order"
        && mode != "--stale-repeat" && mode != "--alternate-confirm") return 2;
    juce::ScopedJuceInitialiser_GUI gui;
    juce::TemporaryFile folder;
    if (! folder.getFile().createDirectory().wasOk()) return 2;
    anamorph::PresetManager::setTestPresetDirectory (folder.getFile());
    try { SplitRepeat probe (key == "return" ? XK_Return : XK_KP_Enter, mode); probe.run(); }
    catch (const std::runtime_error& e) { check (false, e.what()); }
    folder.getFile().deleteRecursively();
    return failures == 0 ? 0 : 1;
}
