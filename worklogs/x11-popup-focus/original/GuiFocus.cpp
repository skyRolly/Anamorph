// Disposable X11 peer audit. No DAW is claimed by this harness.
#include "PluginProcessor.h"
#include "PluginEditor.h"
#include <cstdio>
#include <stdexcept>
#include <string_view>

static int assertions = 0;
static int failures = 0;
static void check (bool ok, const char* message)
{
    ++assertions;
    if (! ok) { ++failures; std::fprintf (stderr, "FAIL: %s\n", message); }
}
namespace anamorph::gui
{
struct ScopeVisualTestAccess
{
    static auto chip (const SpectrumImager& view, int i) { return view.numberChip (i); }
};
}
#include "editor_return_key_tests.h"
using namespace editor_return_key_tests;

class Audit final : private juce::Timer
{
public:
    explicit Audit (std::string_view mode)
    {
        if (x.display == nullptr) throw std::runtime_error ("X11 display");
        a.open (x);
        if (mode == "main" || mode == "keypad") prepareHold (mode == "main" ? XK_Return : XK_KP_Enter);
        else if (mode == "same-click" || mode == "late-click") prepareDismissAndClick (mode == "late-click");
        else if (mode == "two-editors") prepareCrossInstance();
        else if (mode == "external-focus") prepareFocusAway();
        else if (mode == "space") prepareTextSpace();
        else throw std::runtime_error ("unknown audit mode");
    }
    ~Audit() override
    {
        if (other != nullptr) x.close (other);
    }
    void run()
    {
        startTimer (140);
        juce::MessageManager::getInstance()->runDispatchLoop();
        check (step == steps.size(), "all scheduled observations executed");
    }

private:
    X11 x;
    NativeWindow a;
    std::unique_ptr<NativeWindow> b;
    X11::Display* other = nullptr;
    unsigned long otherWindow = 0;
    std::vector<std::function<void()>> steps;
    size_t step = 0;
    int metadata = 0;
    int clicks = 0;

    void require (bool ok, const char* message)
    {
        check (ok, message);
        if (! ok) throw std::runtime_error (message);
    }
    void next (std::function<void()> f) { steps.push_back (std::move (f)); }
    void waitSteps (int count) { for (int i = 0; i < count; ++i) next ([] {}); }
    bool openMenu() const { return juce::Component::getNumCurrentlyModalComponents() != 0; }
    static juce::TextEditor* field (NativeWindow& w)
    {
        return find<juce::TextEditor> (w.editor(), [] (auto&) { return true; });
    }
    void click (juce::Component& c) { x.click (c.localPointToGlobal (c.getLocalBounds().getCentre())); }
    void popup (NativeWindow& host)
    {
        auto* menu = find<juce::Component> (host.editor(), [] (auto& c) { return c.getComponentID() == "presetname"; });
        require (menu != nullptr, "production Preset menu trigger");
        click (*menu);
    }
    void chooseSave (bool hold, unsigned long key)
    {
        next ([&] { popup (a); });
        next ([&] {
            require (openMenu(), "Preset popup opened on native peer");
            for (int i = 0; i <= a.proc->getPresets().entries().size(); ++i) x.tap (XK_Down);
        });
        next ([this, hold, key] {
            if (hold) x.key (key, 1); else x.tap (key);
        });
    }
    void prepareHold (unsigned long key)
    {
        next ([&] {
            require (x.setRepeatRate (x.display, XkbUseCoreKbd, 370, 65) != 0, "pin repeat on isolated display");
            metadata = a.metadata;
        });
        chooseSave (true, key);
        next ([&] {
            auto* f = field (a);
            require (! openMenu() && f != nullptr && f->hasKeyboardFocus (false), "same press opened and focused Save name");
            f->setText ("Unintended hold witness");
        });
        waitSteps (6);
        next ([this, key] {
            x.key (key, 0);
            const bool exists = anamorph::PresetManager::presetDirectory().getChildFile ("Unintended hold witness.anamorph").existsAsFile();
            std::printf ("hold_spurious_file=%d metadata_delta=%d still_open=%d\n", exists, a.metadata - metadata, field (a) != nullptr);
            check (! exists && a.metadata == metadata && field (a) != nullptr,
                   "held menu key must not also submit the newly opened name field");
        });
        next ([&] {
            if (auto* f = field (a))
            {
                f->setText ("Deliberate fresh confirmation");
                x.tap (XK_Return);
            }
        });
        next ([&] {
            const bool exists = anamorph::PresetManager::presetDirectory().getChildFile ("Deliberate fresh confirmation.anamorph").existsAsFile();
            std::printf ("fresh_confirmation_file=%d metadata_delta=%d\n", exists, a.metadata - metadata);
        });
    }
    void prepareDismissAndClick (bool delayed)
    {
        next ([&] { a.set (pid::width, .71f); });
        next ([&] { popup (a); });
        const auto width = [&] {
            auto* slider = find<juce::Slider> (a.editor(), [] (auto& s) { return s.getTitle() == "Width"; });
            require (slider != nullptr, "Width knob for dismissal control");
            return slider;
        };
        next ([&, width] {
            require (openMenu(), "menu remains open before outside click");
            const auto point = width()->localPointToGlobal (width()->getLocalBounds().getCentre());
            require (! juce::Component::getCurrentlyModalComponent (0)->getScreenBounds().contains (point), "test point outside menu");
            click (*width());
        });
        next ([&] { require (! openMenu() && std::abs (a.raw (pid::width) - .71f) < .001f, "dismissal click does not write Width"); });
        if (delayed) waitSteps (6);
        next ([&, width] { click (*width()); });
        next ([&] {
            std::printf ("post_dismiss_width=%.9g numeric_editor=%d\n", double(a.raw(pid::width)), field(a) != nullptr);
        });
    }
    void prepareCrossInstance()
    {
        next ([&] {
            b = std::make_unique<NativeWindow>();
            b->open (x);
            b->window.setTopLeftPosition (1080, 48);
            x.focus (a.window);
        });
        next ([&] { popup (a); });
        next ([&] {
            require (openMenu(), "instance A has modal popup");
            auto* target = find<juce::Component> (b->editor(), [] (auto& c) { return c.getComponentID() == "bypass"; });
            require (target != nullptr && b->raw (pid::bypass) == 0.f, "instance B starts unbypassed");
            clicks = b->events.clicks;
            click (*target);
        });
        next ([&] {
            std::printf ("cross_instance_popup=%d bypass=%.9g added_clicks=%d\n", openMenu(), double(b->raw(pid::bypass)), b->events.clicks - clicks);
        });
    }
    void prepareFocusAway()
    {
        next ([&] { a.window.getPeer()->grabFocus(); });
        next ([&] {
            require (juce::Process::isForegroundProcess(), "initial JUCE foreground flag set by native peer");
            popup (a);
        });
        next ([&] {
            require (openMenu(), "modal popup before focus handoff");
            auto& lib = x.xlib;
            other = X11::symbol<X11::Display* (const char*)> (lib, "XOpenDisplay") (nullptr);
            require (other != nullptr, "external X client connection");
            const auto root = X11::symbol<unsigned long (X11::Display*)> (lib, "XDefaultRootWindow") (other);
            otherWindow = X11::symbol<unsigned long (X11::Display*, unsigned long, int, int, unsigned int, unsigned int,
                                                       unsigned int, unsigned long, unsigned long)> (lib, "XCreateSimpleWindow")
                          (other, root, 1900, 200, 180, 120, 0, 0, 0);
            X11::symbol<int (X11::Display*, unsigned long)> (lib, "XMapWindow") (other, otherWindow);
            auto* menu = juce::Component::getCurrentlyModalComponent (0);
            require (menu->getNumChildComponents() > 0, "native popup rows");
            const auto point = menu->getChildComponent (0)->getScreenBounds().getCentre();
            std::printf ("menu_pointer_in_bounds=%d foreground_before=%d\n", menu->getScreenBounds().contains (point), juce::Process::isForegroundProcess());
            x.motion (x.display, -1, point.x, point.y, 0);
            x.flush (x.display);
            x.focusWindow (other, otherWindow, 2, 0);
            x.flush (other);
        });
        waitSteps (7);
        next ([&] {
            unsigned long actual = 0;
            int revert = 0;
            X11::symbol<int (X11::Display*, unsigned long*, int*)> (x.xlib, "XGetInputFocus") (other, &actual, &revert);
            std::printf ("external_focus=%d popup_after_switch=%d foreground_flag=%d\n", actual == otherWindow, openMenu(), juce::Process::isForegroundProcess());
            require (actual == otherWindow, "X server confirms focus on other client");
            a.close();
        });
        next ([&] { require (! openMenu(), "editor destruction still closes its menu"); });
    }
    void prepareTextSpace()
    {
        chooseSave (false, XK_Return);
        next ([&] {
            auto* f = field (a);
            require (f != nullptr && f->hasKeyboardFocus (false), "active Save name editor");
            f->setText ("first");
            f->moveCaretToEnd();
            x.tap (XK_space);
        });
        next ([&] {
            auto* f = field (a);
            require (f != nullptr && f->getText() == "first ", "Space types in text on the controlled X11 peer");
            auto* cancel = find<juce::Button> (a.editor(), [] (auto& b) { return b.getButtonText() == "Cancel"; });
            require (cancel != nullptr, "focusable Save Preset Cancel button");
            cancel->grabKeyboardFocus();
        });
        next ([&] {
            auto* f = field (a);
            require (f != nullptr && ! f->hasKeyboardFocus (false), "text lost focus before clicking back");
            click (*f);
        });
        next ([&] {
            auto* f = field (a);
            require (f != nullptr && f->hasKeyboardFocus (false), "click restores focus on controlled peer");
            x.tap (XK_Escape);
        });
        next ([&] { require (field (a) == nullptr, "Escape closes the reopened name focus"); });
    }
    void timerCallback() override
    {
        if (step < steps.size())
        {
            try { steps[step++](); return; }
            catch (const std::exception& ex) { std::fprintf (stderr, "stopped at step %zu: %s\n", step, ex.what()); }
        }
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }
};
int main (int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI gui;
    juce::TemporaryFile folder;
    if (argc < 2 || ! folder.getFile().createDirectory().wasOk()) return 2;
    anamorph::PresetManager::setTestPresetDirectory (folder.getFile());
    { Audit probe (argv[1]); probe.run(); }
    folder.getFile().deleteRecursively();
    std::printf ("%d assertions, %d failures\n", assertions, failures);
    return failures == 0 ? 0 : 1;
}
