#include "PluginProcessor.h"
#include "PluginEditor.h"

#include <cstdio>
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
constexpr int pressEvent = KeyPress;
#undef KeyPress

using namespace editor_return_key_tests;

class SplitRepeat final : private juce::Timer, private juce::KeyListener
{
public:
    SplitRepeat (unsigned long symbol, bool stopAfterOpeningPress)
        : keysym (symbol), abortHeld (stopAfterOpeningPress)
    {
        require (x.display != nullptr && observer != nullptr, "test display");
        host.open (x);
    }

    ~SplitRepeat() override
    {
        if (field != nullptr) field->removeKeyListener (this);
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
                    sendRepeatEvent (KeyRelease);
                    return;
                case 4:
                    require (releases == 1 && presses == 0 && physicalAtRelease,
                             "release reached field before paired press, with key physically held");
                    sendRepeatEvent (pressEvent);
                    return;
                case 5:
                {
                    require (presses == 1 && physicalAtPress, "paired press reached the same field while key stayed held");
                    const bool saved = anamorph::PresetManager::presetDirectory().getChildFile ("Split repeat.anamorph").existsAsFile();
                    std::printf ("split_repeat release_delivered=%d press_delivered=%d down_at_release=%d down_at_press=%d wrote=%d metadata_delta=%d\n",
                                 releases, presses, physicalAtRelease, physicalAtPress, saved, host.metadata - before);
                    check (! saved && host.metadata == before && field != nullptr && field->hasKeyboardFocus (false),
                           "a separated repeat pair must leave the Save field open without writing a preset");
                    break;
                }
            }
        }
        catch (const std::runtime_error& e) { check (false, e.what()); }
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }

    X11 x;
    NativeWindow host;
    Display* observer = X11::symbol<decltype (XOpenDisplay)> (x.xlib, "XOpenDisplay") (nullptr);
    juce::Component::SafePointer<juce::TextEditor> field;
    const unsigned long keysym;
    const bool abortHeld;
    int step = 0, releases = 0, presses = 0, before = 0;
    bool physicalAtRelease = false, physicalAtPress = false, openingKeyDown = false;
};

int main (int argc, char** argv)
{
    if (argc < 2 || argc > 3) return 2;
    const std::string_view key = argv[1];
    const bool abortHeld = argc == 3;
    if (key != "return" && key != "keypad") return 2;
    if (abortHeld && std::string_view (argv[2]) != "--abort-held") return 2;
    juce::ScopedJuceInitialiser_GUI gui;
    juce::TemporaryFile folder;
    if (! folder.getFile().createDirectory().wasOk()) return 2;
    anamorph::PresetManager::setTestPresetDirectory (folder.getFile());
    try { SplitRepeat probe (key == "return" ? XK_Return : XK_KP_Enter, abortHeld); probe.run(); }
    catch (const std::runtime_error& e) { check (false, e.what()); }
    folder.getFile().deleteRecursively();
    return failures == 0 ? 0 : 1;
}
