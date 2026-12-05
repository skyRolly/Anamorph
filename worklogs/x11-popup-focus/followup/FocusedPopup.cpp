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
    if (! ok)
    {
        ++failures;
        std::fprintf (stderr, "FAIL: %s\n", message);
    }
}

namespace anamorph::gui
{
struct ScopeVisualTestAccess
{
    static auto chip (const SpectrumImager& view, int i) { return view.numberChip (i); }
};
}

#include "editor_return_key_tests.h"
#include <X11/Xlib.h>

using namespace editor_return_key_tests;

class FocusProbe final : private juce::Timer
{
public:
    explicit FocusProbe (bool injectStale)
        : stale (injectStale)
    {
        require (x.display != nullptr, "independent XTest client opened");
        require (external != nullptr, "external X11 client opened");
        host.open (x);
    }

    ~FocusProbe() override
    {
        if (external != nullptr)
            symbol<decltype (XCloseDisplay)> ("XCloseDisplay") (external);
    }

    void run()
    {
        startTimer (20);
        juce::MessageManager::getInstance()->runDispatchLoop();
    }

private:
    template<class Fn> Fn* symbol (const char* name) { return X11::symbol<Fn> (x.xlib, name); }
    static void require (bool ok, const char* message)
    {
        check (ok, message);
        if (! ok) throw std::runtime_error (message);
    }

    Window serverFocus()
    {
        Window focus = 0;
        int revert = 0;
        symbol<decltype (XGetInputFocus)> ("XGetInputFocus") (external, &focus, &revert);
        return focus;
    }

    juce::Point<int> serverPointer()
    {
        Window root = 0, child = 0;
        int xRoot = 0, yRoot = 0, xChild = 0, yChild = 0;
        unsigned mask = 0;
        require (symbol<decltype (XQueryPointer)> ("XQueryPointer") (external, rootWindow, &root, &child,
                 &xRoot, &yRoot, &xChild, &yChild, &mask) != 0, "X server returned pointer coordinates");
        return { xRoot, yRoot };
    }

    static juce::Component* currentMenu()
    {
        return juce::Component::getCurrentlyModalComponent (0);
    }

    void openMenu()
    {
        auto* trigger = find<juce::Component> (host.editor(), [] (auto& c) { return c.getComponentID() == "presetname"; });
        require (trigger != nullptr, "production Preset menu trigger exists");
        x.click (trigger->getScreenBounds().getCentre());
    }

    void boundary()
    {
        // Every stage returns to the JUCE event loop. Server round trips
        // order requests across the XTest and independent focus clients.
        const auto peerWindow = static_cast<Window> (reinterpret_cast<std::uintptr_t> (host.window.getPeer()->getNativeHandle()));
        switch (stage)
        {
            case 0:
                require (serverFocus() == peerWindow && juce::Process::isForegroundProcess(),
                         "editor peer owns native input focus and JUCE foreground flag");
                editor = &host.editor();
                openMenu();
                ++stage;
                break;
            case 1:
            {
                auto* popup = currentMenu();
                if (popup == nullptr) return;
                require (popup->getNumChildComponents() > 0, "native Preset popup has rows");
                menu = popup;
                rootWindow = symbol<decltype (XDefaultRootWindow)> ("XDefaultRootWindow") (external);
                otherWindow = symbol<decltype (XCreateSimpleWindow)> ("XCreateSimpleWindow") (external, rootWindow,
                                      1880, 200, 180, 120, 0, 0, 0);
                symbol<decltype (XMapWindow)> ("XMapWindow") (external, otherWindow);
                const auto point = popup->getChildComponent (0)->getScreenBounds().getCentre();
                require (x.motion (x.display, -1, point.x, point.y, 0) != 0, "XTest moved the pointer over the popup");
                symbol<int (X11::Display*, int)> ("XSync") (x.display, 0);
                ++stage;
                break;
            }
            case 2:
            {
                const auto actual = serverPointer();
                require (menu != nullptr && currentMenu() == menu.getComponent()
                         && menu->getScreenBounds().contains (actual), "observed X pointer is inside the live Preset popup");
                require (serverFocus() == peerWindow && juce::Process::isForegroundProcess(), "foreground flag is true immediately before handoff");
                std::printf ("pointer=%d,%d in_popup=1 foreground_before=1\n", actual.x, actual.y);
                symbol<decltype (XSetInputFocus)> ("XSetInputFocus") (external, otherWindow, RevertToParent, CurrentTime);
                if (stale)
                {
                    // Targeted negative control. Process the real FocusOut and then
                    // inject only a FocusIn notification. X input focus stays external,
                    // but JUCE's own FocusIn handler sets the foreground latch again.
                    XEvent event {};
                    event.xfocus.type = FocusIn;
                    event.xfocus.display = external;
                    event.xfocus.window = peerWindow;
                    event.xfocus.mode = NotifyNormal;
                    event.xfocus.detail = NotifyNonlinear;
                    require (symbol<decltype (XSendEvent)> ("XSendEvent") (external, peerWindow, 0, FocusChangeMask, &event) != 0,
                             "control queued synthetic FocusIn after genuine handoff");
                }
                require (serverFocus() == otherWindow, "separate X11 client acquired real focus");
                handoff = juce::Time::getMillisecondCounter();
                ++stage;
                break;
            }
            case 3:
                if ((! juce::Process::isForegroundProcess() && currentMenu() == nullptr && ! stale)
                    || juce::Time::getMillisecondCounter() - handoff >= 750u)
                {
                    const bool foreground = juce::Process::isForegroundProcess();
                    const bool popupOpen = currentMenu() != nullptr;
                    const bool alive = editor != nullptr && host.window.getContentComponent() == editor.getComponent();
                    std::printf ("external_focus=%d foreground_after=%d popup_before_teardown=%d editor_alive=%d\n",
                                 serverFocus() == otherWindow, foreground, popupOpen, alive);
                    require (serverFocus() == otherWindow && alive, "focus-loss assertions run while the external client has focus and editor is alive");
                    check (! foreground, "FocusOut cleared the foreground latch before teardown");
                    check (! popupOpen, "the actual Preset popup closed before editor teardown");
                    if (popupOpen) juce::PopupMenu::dismissAllActiveMenus();
                    x.focus (host.window);
                    ++stage;
                }
                break;
            case 4:
                if (serverFocus() == peerWindow && juce::Process::isForegroundProcess())
                {
                    openMenu();
                    ++stage;
                }
                break;
            case 5:
                if (currentMenu() != nullptr)
                {
                    require (editor != nullptr, "live editor has reopened the Preset popup for destruction control");
                    host.close();
                    ++stage;
                }
                break;
            case 6:
                require (editor == nullptr && currentMenu() == nullptr, "editor destruction closes an independently reopened popup");
                finish();
                break;
        }
    }

    void finish()
    {
        stopTimer();
        juce::MessageManager::getInstance()->stopDispatchLoop();
    }

    void timerCallback() override
    {
        try
        {
            require (juce::Time::getMillisecondCounter() - started < 5000u, "bounded native focus probe");
            boundary();
        }
        catch (const std::runtime_error&)
        {
            finish();
        }
    }

    X11 x;
    NativeWindow host;
    Display* external = symbol<decltype (XOpenDisplay)> ("XOpenDisplay") (nullptr);
    Window rootWindow = 0, otherWindow = 0;
    juce::Component::SafePointer<juce::Component> menu, editor;
    const bool stale;
    const uint32_t started = juce::Time::getMillisecondCounter();
    uint32_t handoff = 0;
    int stage = 0;
};

int main (int argc, char** argv)
{
    const bool stale = argc == 2 && std::string_view (argv[1]) == "--stale-foreground-control";
    if (argc != (stale ? 2 : 1)) return 2;
    juce::ScopedJuceInitialiser_GUI gui;
    juce::TemporaryFile folder;
    if (! folder.getFile().createDirectory().wasOk()) return 2;
    anamorph::PresetManager::setTestPresetDirectory (folder.getFile());
    try { FocusProbe probe (stale); probe.run(); }
    catch (const std::runtime_error& e) { check (false, e.what()); }
    folder.getFile().deleteRecursively();
    std::printf ("%d assertions, %d failures\n", assertions, failures);
    return failures == 0 ? 0 : 1;
}
