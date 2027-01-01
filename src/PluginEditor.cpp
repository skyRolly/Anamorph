#include "PluginEditor.h"
#include "gui/PhysicalMouseButtons.h"
#include <cmath>
#include <cstring>
using namespace anamorph::gui;

// Tooltips read terser without a trailing full stop (#3). Applied centrally so
// every control set up through the helpers is covered.
static juce::String tidyTip (const juce::String& tip)
{
    auto t = tip.trim();
    while (t.endsWithChar ('.')) t = t.dropLastCharacters (1).trimEnd();
    return t;
}

// WIDEN and its Style/Focus companion are laid out as equal halves of their row, with this gap
// between them. Taking the same slice off each end leaves a gap of `rowWidth - 2 * w`, whose midpoint
// is `w + (rowWidth - 2w) / 2 == rowWidth / 2` -- so "equal boxes" and "the seam is centred on the
// module" are one constraint, not two, for odd and even widths alike. The Style/Focus LABEL takes the
// identical slice from the identical row width, which is what keeps it left-aligned with its box
// rather than merely near it.
//
// FILE SCOPE on purpose. As a block-scope `constexpr` inside resized() it was read from a
// capture-less lambda, which GCC and Clang accept -- reading a constexpr value is not an odr-use, so
// no capture is required -- but MSVC 19.51 rejects it (C3493, "cannot be implicitly captured because
// no default capture mode has been specified") and took the whole Windows build with it. A namespace
// -scope constant has no storage duration to capture, so every compiler agrees.
static constexpr int kAlgoRowGap = 6;
static int algoBoxWidth (int rowWidth) { return (rowWidth - kAlgoRowGap) / 2; }

// Fallback for builds that bypass CMake (which always defines the real value
// from `project VERSION`); deliberately not a release number so it can't go stale.
#ifndef ANAMORPH_VERSION_STRING
 #define ANAMORPH_VERSION_STRING "0.0.0-dev"
#endif
#ifndef ANAMORPH_BUILD_NUMBER
 #define ANAMORPH_BUILD_NUMBER "0"
#endif

// ============================================================================
void AnamorphAudioProcessorEditor::Backdrop::paint (juce::Graphics& g)
{
    // While revealing (Persistence drag), only partially dim and partially fade the
    // panel so the live vectorscope shows through -- the bar/controls on top stay
    // fully opaque (#26).
    const float dimA   = juce::jmap (reveal, 0.0f, 1.0f, 0.80f, 0.34f);
    const float panelA = juce::jmap (reveal, 0.0f, 1.0f, 1.0f, 0.30f);
    g.fillAll (juce::Colour (0x06080b).withAlpha (dimA));

    const auto pf = panel.toFloat();

    // Soft, feathered outer shadow just outside the panel -- subtle, not too dark
    // or too long (Settings, #14). Drawn before the panel so it sits behind it.
    if (dropShadow && panelA >= 0.999f)
    {
        for (int i = 5; i >= 0; --i)
        {
            const float t  = (float) i / 5.0f;            // 0 inner .. 1 outer
            const float ex = 1.5f + t * 13.0f;            // moderate feather range
            g.setColour (juce::Colours::black.withAlpha (0.13f * (1.0f - t)));
            g.fillRoundedRectangle (pf.expanded (ex).translated (0.0f, 2.5f), 12.0f + ex);
        }
    }

    if (panelA >= 0.999f) // solid (normal) state
    {
        if (lensFlare)
        {
            // About panel: the brighter 0.5.5 glass (background + edges) plus the
            // 0.5.5 anamorphic flare, now STATIC in the top-left corner -- exactly
            // the look from the reference screenshot (#3).
            const auto base = colours::bgPanel;
            juce::ColourGradient gr (base.brighter (0.13f), pf.getRight(), pf.getY(),
                                     base.darker  (0.32f), pf.getX(),     pf.getBottom(), false);
            gr.addColour (0.5, base.darker (0.04f));
            g.setGradientFill (gr);
            g.fillRoundedRectangle (pf, 12.0f);
            paintBrightEdges (g, pf, 12.0f);
            paintFlare (g, pf);
        }
        else
        {
            glass::fillPanel (g, pf, 12.0f, colours::bgPanel); // Settings: subtle glass
        }
    }
    else // mid-reveal (Persistence drag): the SAME glass, just composited see-through,
    {    // so it never switches to a different "faded" style when revealed (#1).
        juce::ColourGradient gr (colours::bgPanel.brighter (0.04f).withAlpha (panelA), pf.getCentreX(), pf.getY(),
                                 colours::bgPanel.darker (0.20f).withAlpha (panelA), pf.getCentreX(), pf.getBottom(), false);
        g.setGradientFill (gr);
        g.fillRoundedRectangle (pf, 12.0f);
        glass::drawEdges (g, pf, 12.0f, panelA);
    }

    if (aboutText)
    {
        const juce::String copyright = juce::String::charToString ((juce::juce_wchar) 0x00A9); // © (no mojibake, #3)
        const juce::String emdash    = juce::String::charToString ((juce::juce_wchar) 0x2014); // —

        auto r = panel.reduced (30, 26);
        g.setColour (colours::text);
        g.setFont (juce::Font (juce::FontOptions (28.0f)).withExtraKerningFactor (0.16f));
        g.drawText ("ANAMORPH", r.removeFromTop (38), juce::Justification::topLeft);

        g.setColour (colours::accent);
        g.setFont (juce::Font (juce::FontOptions (12.0f)).withExtraKerningFactor (0.22f));
        g.drawText ("STEREO TOOLS", r.removeFromTop (20), juce::Justification::topLeft);

        r.removeFromTop (14);
        g.setColour (colours::textDim);
        g.setFont (juce::Font (juce::FontOptions (13.0f)));
        g.drawText (juce::String ("Version ") + ANAMORPH_VERSION_STRING + "   build " + ANAMORPH_BUILD_NUMBER,
                    r.removeFromTop (18), juce::Justification::topLeft);
        g.drawText ("RollyTech", r.removeFromTop (18), juce::Justification::topLeft); // RollyTech (#5)

        r.removeFromTop (10);
        // One flowing sentence that word-wraps naturally (#3): no hard break
        // before "keep mono compatibility".
        const juce::String desc =
            "A stereo-field toolkit: turn mono into stereo, shape width, and keep "
            "mono compatibility " + emdash + " all around a precision vectorscope.";
        g.drawFittedText (desc, r.removeFromTop (60), juce::Justification::topLeft, 4);

        // Copyright line at the bottom of the panel (#3).
        g.setColour (colours::textDim.withAlpha (0.7f));
        g.setFont (juce::Font (juce::FontOptions (11.0f)));
        g.drawText (copyright + " 2027 RollyTech. All rights reserved.",
                    panel.reduced (30, 18).removeFromBottom (16), juce::Justification::bottomLeft);
    }
}

// The 0.5.5 bright glass EDGES, kept only for the About panel so it matches the
// reference screenshot while the rest of the UI uses the calmer glass (#3).
void AnamorphAudioProcessorEditor::Backdrop::paintBrightEdges (juce::Graphics& g, juce::Rectangle<float> bounds, float radius)
{
    auto r = bounds.reduced (0.5f);
    const float W = r.getWidth(), H = r.getHeight();
    g.setColour (anamorph::gui::colours::outline.withAlpha (0.85f));
    g.drawRoundedRectangle (r, radius, 1.0f);
    {
        juce::ColourGradient gr (juce::Colours::white.withAlpha (0.62f), r.getX(), r.getY(),
                                 juce::Colours::white.withAlpha (0.0f), r.getX() + W * 0.34f, r.getY() + H * 0.34f, false);
        g.setGradientFill (gr); g.drawRoundedRectangle (r, radius, 1.9f);
    }
    {
        juce::ColourGradient gr (juce::Colours::white.withAlpha (0.32f), r.getRight(), r.getBottom(),
                                 juce::Colours::white.withAlpha (0.0f), r.getRight() - W * 0.24f, r.getBottom() - H * 0.24f, false);
        g.setGradientFill (gr); g.drawRoundedRectangle (r, radius, 1.5f);
    }
    {
        auto ri = r.reduced (1.8f);
        const float rr = juce::jmax (0.5f, radius - 1.6f);
        juce::ColourGradient gr (juce::Colours::white.withAlpha (0.13f), r.getX(), r.getY(),
                                 juce::Colours::white.withAlpha (0.0f), ri.getCentreX(), ri.getCentreY(), false);
        g.setGradientFill (gr); g.drawRoundedRectangle (ri, rr, 1.4f);
    }
}

// The exact 0.5.5 anamorphic flare, but with the "cursor" pinned STATIC in the
// top-left corner -- the reference screenshot was that flare with the mouse there
// (#3). No longer follows the cursor, so the URL-hover restyle is gone too (#9).
void AnamorphAudioProcessorEditor::Backdrop::paintFlare (juce::Graphics& g, juce::Rectangle<float> pf)
{
    using anamorph::gui::colours::accent;
    using anamorph::gui::colours::accent2;

    juce::Graphics::ScopedSaveState save (g);
    juce::Path clip; clip.addRoundedRectangle (pf, 12.0f);
    g.reduceClipRegion (clip);

    // Pinned to the EXACT top-left corner -- where the 0.5.5 cursor flare clamped
    // (jlimit) when the mouse went to/beyond the corner. That is the look the
    // reference screenshot captured (#6).
    const float mx   = pf.getX();
    const float my   = pf.getY();
    const float frac = juce::jlimit (0.05f, 0.95f, (mx - pf.getX()) / pf.getWidth());
    const juce::Colour hot (0xfff4f8ff);

    // Wide-angle corner distortion: radial vignettes toward TL and BR corners.
    for (auto corner : { pf.getTopLeft(), pf.getBottomRight() })
    {
        juce::ColourGradient vig (juce::Colours::transparentBlack, pf.getCentreX(), pf.getCentreY(),
                                  juce::Colours::black.withAlpha (0.22f), corner.x, corner.y, true);
        g.setGradientFill (vig);
        g.fillRect (pf);
    }

    // Horizontal anamorphic streak: three stacked layers, brightest at the flare.
    for (int layer = 0; layer < 3; ++layer)
    {
        const float hh = (float) (3 - layer) * 6.0f + 1.0f;
        const float a  = (layer == 2) ? 0.55f : (layer == 1 ? 0.20f : 0.09f);
        const juce::Colour core = (layer == 2) ? hot : juce::Colour (0xffdfeaff);
        juce::ColourGradient hg (core.withAlpha (0.0f), pf.getX(), my,
                                 core.withAlpha (0.0f), pf.getRight(), my, false);
        hg.addColour (juce::jlimit (0.01, 0.99, (double) frac - 0.30), accent2.withAlpha (a * 0.35f));
        hg.addColour (frac, core.withAlpha (a));
        hg.addColour (juce::jlimit (0.01, 0.99, (double) frac + 0.30), accent.withAlpha (a * 0.35f));
        g.setGradientFill (hg);
        g.fillRect (pf.getX(), my - hh * 0.5f, pf.getWidth(), hh);
    }

    // Chromatic fringe lines: cool blue above, teal below.
    g.setColour (accent2.withAlpha (0.16f)); g.fillRect (pf.getX(), my - 3.0f, pf.getWidth(), 1.0f);
    g.setColour (accent .withAlpha (0.16f)); g.fillRect (pf.getX(), my + 2.0f, pf.getWidth(), 1.0f);

    // Hot radial core + a tight white centre.
    {
        juce::ColourGradient core (hot.withAlpha (0.60f), mx, my,
                                   juce::Colours::transparentBlack, mx + 34.0f, my, true);
        g.setGradientFill (core);
        g.fillEllipse (mx - 34.0f, my - 34.0f, 68.0f, 68.0f);
        g.setColour (juce::Colours::white.withAlpha (0.75f));
        g.fillEllipse (mx - 2.6f, my - 2.6f, 5.2f, 5.2f);
    }

    // Glass refraction where the streak meets the left / right edges.
    g.setColour (hot.withAlpha (0.50f));
    g.fillEllipse (pf.getX() - 3.0f,     my - 3.0f, 6.0f, 6.0f);
    g.fillEllipse (pf.getRight() - 3.0f, my - 3.0f, 6.0f, 6.0f);
}

void AnamorphAudioProcessorEditor::ABControl::paint (juce::Graphics& g)
{
    // Racetrack / stadium frame: micro-gradient fill + soft accent edge glow (#6).
    auto b = getLocalBounds().toFloat().reduced (1.0f);
    const float rad = b.getHeight() * 0.5f;

    g.setColour (colours::accent.withAlpha (0.10f));
    g.fillRoundedRectangle (b.expanded (1.6f), rad + 1.6f);

    const float hovA = animOr (*this, "hovA", hovered); // eased hover wash (#10/F3)
    const float lift = 0.06f + 0.10f * hovA;
    juce::ColourGradient gr (colours::bgRaised.brighter (lift), b.getX(), b.getY(),
                             colours::bgRaised.darker (0.12f),   b.getX(), b.getBottom(), false);
    g.setGradientFill (gr);
    g.fillRoundedRectangle (b, rad);
    g.setColour (colours::outline.brighter (0.12f).interpolatedWith (colours::accent.withAlpha (0.6f), hovA));
    g.drawRoundedRectangle (b, rad, 1.0f);

    const int active = getActive ? getActive() : 0;
    auto inner = getLocalBounds();
    g.setFont (juce::Font (juce::FontOptions (14.0f)).withExtraKerningFactor (0.04f));

    auto aRect = inner.removeFromLeft (juce::roundToInt ((float) inner.getWidth() * 0.40f));
    auto bRect = inner.removeFromRight (juce::roundToInt ((float) getWidth() * 0.40f));

    g.setColour (colours::textDim.withAlpha (0.7f));
    g.drawText ("/", inner, juce::Justification::centred);
    g.setColour (active == 0 ? colours::accent : colours::textDim);
    g.drawText ("A", aRect, juce::Justification::centredRight);
    g.setColour (active == 1 ? colours::accent : colours::textDim);
    g.drawText ("B", bRect, juce::Justification::centredLeft);
}

// ============================================================================
namespace
{
constexpr int savePanelWidth = 340;
constexpr int savePanelMargin = 24;
constexpr int saveFieldHeight = 28;

void setupSaveHeading (juce::Label& title, const juce::String& text)
{
    title.setText (text.toUpperCase(), juce::dontSendNotification);
    title.setColour (juce::Label::textColourId, colours::textDim);
    title.setFont (juce::Font (juce::FontOptions (12.0f)).withExtraKerningFactor (0.2f));
}

void layoutSaveActions (juce::Rectangle<int> row, juce::TextButton& action, juce::TextButton& cancel)
{
    cancel.setBounds (row.removeFromRight (72));
    row.removeFromRight (8);
    action.setBounds (row.removeFromRight (72));
}

bool isFreshSaveReturn (const juce::KeyPress& key)
{
   #if defined (JUCE_ANAMORPH_ORDERED_X11_CONFIRMATION)
    return key.getX11Confirmation() == juce::KeyPress::X11Confirmation::fresh;
   #elif defined (JUCE_ANAMORPH_ORDERED_DARWIN_CONFIRMATION)
    return key.getDarwinConfirmation() == juce::KeyPress::DarwinConfirmation::fresh;
   #elif defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION)
    return key.consumeWindowsConfirmation();
   #else
    juce::ignoreUnused (key);
    return false; // Explicit unpatched comparisons cannot attest to this key.
   #endif
}
}

void AnamorphAudioProcessorEditor::addSaveAction (juce::Component& panel, juce::TextButton& button)
{
    registerAnimated (button);
    panel.addAndMakeVisible (button);
}

// A new pair of buttons for each question. JUCE drops posted clicks when
// their component is destroyed. No queued Save or old Replace can accept
// a later question, even for an identical name.
struct AnamorphAudioProcessorEditor::Replacement final : juce::Component
{
    using Manager = anamorph::PresetManager;

    struct Choice final : ActionButton<juce::TextButton>
                       #if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CHOICE)
                        , juce::detail::AnamorphWindowsConfirmationTarget
                       #endif
    {
        using ActionButton::ActionButton;

        bool keyPressed (const juce::KeyPress& key) override
        {
            if (key.isKeyCode (juce::KeyPress::returnKey))
            {
                if (isShowing() && isEnabled() && hasKeyboardFocus (false)
                    && key == juce::KeyPress::returnKey && isFreshSaveReturn (key))
                    triggerClick();
                return true;
            }

            if (key.isKeyCode (juce::KeyPress::spaceKey))
            {
               #if JUCE_WINDOWS
                // A queued WM_CHAR may carry modifiers sampled *after* Space.
                // Only the peer's original chord can reach the button command.
               #if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CHOICE)
                if (key.consumeWindowsConfirmation())
                    return ActionButton::keyPressed (key);
               #endif
                return false;
               #else
                if (spaceHeld) return true;
                spaceHeld = true;
               #endif
            }
            return ActionButton::keyPressed (key);
        }

       #if ! JUCE_WINDOWS
        void focusGained (FocusChangeType cause) override
        {
            spaceHeld = juce::KeyPress::isKeyCurrentlyDown (juce::KeyPress::spaceKey);
            juce::TextButton::focusGained (cause);
        }

        bool keyStateChanged (bool down) override
        {
            if (! down && ! juce::KeyPress::isKeyCurrentlyDown (juce::KeyPress::spaceKey))
                spaceHeld = false;
            return juce::TextButton::keyStateChanged (down);
        }

        bool spaceHeld = false;
       #endif
    };

    Replacement (AnamorphAudioProcessorEditor& parent, Manager::SavePlan target)
        : owner (parent), plan (std::move (target)), entered (parent.saveNameEditor.getText()),
          selection (parent.saveNameEditor.getHighlightedRegion())
    {
        const auto name = entered.trim();
        setTitle (question);
        setDescription (name);
        setupSaveHeading (heading, question);
        heading.setAccessible (false); // Already named by the group.
        addAndMakeVisible (heading);
        setFocusContainerType (FocusContainerType::keyboardFocusContainer);
        replace.setExplicitFocusOrder (1);
        cancel.setExplicitFocusOrder (2);

        for (auto* button : { &replace, &cancel })
        {
            button->setTitle (button->getButtonText());
            // VoiceOver also uses the description as the native label.
            button->setDescription (button->getButtonText() + ". " + question + ". " + name + ". " + warning);
            owner.addSaveAction (*this, *button);
        }
        replace.onClick = [live = SafePointer<Replacement> (this)]
        {
            if (live != nullptr) live->owner.finishReplacement (*live, true);
        };
        cancel.onClick = [live = SafePointer<Replacement> (this)]
        {
            if (live != nullptr) live->owner.finishReplacement (*live, false);
        };

        juce::AttributedString text;
        text.append (name, juce::Font (juce::FontOptions (14.0f)), colours::text);
        text.setWordWrap (juce::AttributedString::WordWrap::byChar);
        text.setJustification (juce::Justification::centredLeft);
        label.createLayout (text, (float) (savePanelWidth - 2 * (savePanelMargin + nameInset)));
        const int nameHeight = juce::jmax (saveFieldHeight, 12 + (int) std::ceil (label.getHeight()));
        setSize (savePanelWidth, 150 + nameHeight);
    }

    std::unique_ptr<juce::AccessibilityHandler> createAccessibilityHandler() override
    {
        return std::make_unique<juce::AccessibilityHandler> (*this, juce::AccessibilityRole::group);
    }

    void paint (juce::Graphics& g) override
    {
        // Same size and alignment as the editable field, without a caret or
        // focus outline. The name can wrap even without a word boundary.
        g.setColour (colours::bg);
        g.fillRoundedRectangle (targetBounds.toFloat(), 4.0f);
        label.draw (g, targetBounds.reduced (nameInset, 0).toFloat());
        g.setColour (colours::textDim);
        g.setFont (juce::Font (juce::FontOptions (13.0f)));
        g.drawText (warning, targetBounds.withY (targetBounds.getBottom() + 8).withHeight (20),
                    juce::Justification::centredLeft);
    }

    void resized() override
    {
        auto in = getLocalBounds().reduced (savePanelMargin, 18);
        heading.setBounds (in.removeFromTop (20));
        in.removeFromTop (10);
        targetBounds = in.removeFromTop (getHeight() - 150);
        layoutSaveActions (in.removeFromBottom (26), replace, cancel);
    }

    bool keyPressed (const juce::KeyPress& key) override
    {
        if (! key.isKeyCode (juce::KeyPress::escapeKey)) return false;
        owner.finishReplacement (*this, false);
        return true;
    }

    AnamorphAudioProcessorEditor& owner;
    Manager::SavePlan plan;
    const juce::String entered;
    const juce::Range<int> selection;
    const juce::String question { "Replace existing preset" }, warning { "This can't be undone." };
    static constexpr int nameInset = 6;
    juce::Label heading;
    juce::Rectangle<int> targetBounds;
    juce::TextLayout label;
    Choice replace { "Replace" }, cancel { "Cancel" };
};

AnamorphAudioProcessorEditor::AnamorphAudioProcessorEditor (AnamorphAudioProcessor& p)
    : juce::AudioProcessorEditor (p), processor (p)
{
    setLookAndFeel (&lnf);
    tooltips.setLookAndFeel (&lnf);
    tooltips.tooltipsEnabled = [this] { return tooltipsOn; }; // gate at the source; see GatedTooltipWindow
    // The live hit test the tooltip needs to check JUCE's CACHED component-under-the-mouse
    // against the pointer's real position -- see TooltipSource in PluginEditor.h. Deliberately
    // this editor only: a point outside it belongs to some other window, and answering nullptr
    // there means "no tip", which is the same thing JUCE does with a component it cannot use.
    tooltips.componentAt = [this] (juce::Point<int> screenPos) -> juce::Component*
    {
        if (! isShowing())
            return nullptr;
        const auto local = getLocalPoint (nullptr, screenPos);
        return getLocalBounds().contains (local) ? getComponentAt (local) : nullptr;
    };

    // Pop-up dismissal shield (see PopupShield). Added once and left VISIBLE; it paints nothing and
    // only starts intercepting while a menu is on screen, so it never disturbs hover or the cursor.
    // EVERY look-and-feel a combo can carry reports through the same hook -- compactCombo and
    // simpleCombo derive from AnamorphLookAndFeel, and a menu carries the look-and-feel of the box
    // that opened it, so a drop-down styled by either of them would otherwise go unseen and its
    // dismissing click would reach a control. Adding a look-and-feel to this editor means adding it
    // here.
    addAndMakeVisible (popupShield);   // visible but inert; refreshPopupShield toggles interception
    for (auto* laf : { (anamorph::gui::AnamorphLookAndFeel*) &lnf,
                       (anamorph::gui::AnamorphLookAndFeel*) &compactCombo,
                       (anamorph::gui::AnamorphLookAndFeel*) &simpleCombo })
        laf->onPopupMenuWindowCreated = [this] (juce::Component& w) { notePopupMenuOpened (w); };
   #if JUCE_MAC
    // juce::TooltipWindow declares itself OPAQUE (its constructor calls
    // setOpaque(true)) while our LookAndFeel's drawTooltip deliberately leaves
    // the pixels OUTSIDE the rounded capsule unpainted -- undefined pixels in a
    // window that promised to fill its bounds. What renders there depends on the
    // compositing pipeline: Intel and Rosetta happened to show the stale
    // (transparent) layer backing, but Apple-Silicon-NATIVE AppKit initialises
    // the opaque layer-backed window with its background colour first -- the
    // opaque white corner rectangle around the tooltip (0.8.10 report; same
    // undefined-pixels class as KI-006's black corners on uncomposited X11).
    // Declaring the window non-opaque makes the peer create a transparent
    // NSWindow (clear background) and CLEAR the backing to alpha-0 on every
    // paint, so the corners are genuinely transparent by contract on every
    // pipeline. macOS-gated: other platforms keep their current (working)
    // behaviour -- uncomposited Linux keeps the KI-006 corner pre-fill.
    tooltips.setOpaque (false);
   #endif

    setOpaque (true); // fill our bounds every paint -> no see-through flash on a scale resize (#13)
    openGLContext.setContinuousRepainting (false);
   #if ! (JUCE_LINUX || JUCE_BSD)
    // GPU-composite the editor on macOS and Windows (real GPUs). NOT on Linux/X11: attaching a GL
    // context there adds an embedded child X11 window whose ConfigureNotify events the host's
    // XEmbedComponent turns into async lambdas capturing a raw `this`; under a host that rapidly
    // opens/closes the editor (pluginval "Editor Automation", and real Linux DAWs) one of those
    // lambdas fires after the editor window is gone -> use-after-free inside JUCE's X11 embedding.
    // This is HOST-side (JUCE's XEmbedComponent), not a plugin defect: a core dump of the reproduced
    // crash lands in juce::XEmbedComponent::Pimpl::handleX11Event's lambda under runDispatchLoop
    // (ADR-0011 / INC-006 / KI-003). The CPU paint path is visually identical, so Linux renders
    // without GL. macOS runs GL + the same editor automation green, confirming the plugin's GL code
    // is sound. On the GPU-less Windows CI runner the editor GUI tests can't be hosted at all (both
    // GL and CPU mode fail there), so they are skipped on that runner only (--skip-gui-tests, KI-007);
    // real Windows machines have a GPU and render on GL as designed.
    openGLContext.attachTo (*this);
   #endif

    scope = std::make_unique<Vectorscope> (processor.getEngine().getScopeBuffer());
    balanceMeter = std::make_unique<StereoMeter> (processor.getEngine().getCorrelation(),
                       StereoMeter::Orientation::Horizontal, StereoMeter::Type::Balance);
    corrMeter = std::make_unique<StereoMeter> (processor.getEngine().getCorrelation(),
                       StereoMeter::Orientation::Vertical, StereoMeter::Type::Correlation);
    levelMeter = std::make_unique<LevelMeter> (processor.getEngine().getLevels());
    addAndMakeVisible (*scope);
    addAndMakeVisible (*balanceMeter);
    addAndMakeVisible (*corrMeter);
    addChildComponent (*levelMeter);

    // --- Top bar ---
    titleButton.setComponentID ("ghost");
    titleButton.onClick = [this] { showAbout (true); };
    addAndMakeVisible (titleButton);

    abControl.getActive = [this] { return processor.abActiveSlot(); };
    // The destination is the PROCESSOR's to derive, after it has adopted any pending
    // host restore: computing it here from abActiveSlot() read a slot the restore was
    // about to change and made the toggle a no-op (D-2 round 10, ADR-0036 §18).
    abControl.onToggle = [weakThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)]
    {
        // The command may synchronously destroy the editor and this callback.
        // Keep the weak reference itself alive on the stack across the call.
        const auto safeThis = weakThis;
        if (safeThis == nullptr) return;
        safeThis->processor.abToggle();
        if (safeThis == nullptr) return;
        safeThis->knobSweepTime = 0.45;
        safeThis->refreshPresetDisplay();
        if (safeThis != nullptr) safeThis->repaint();
    };
    abControl.setTooltip ("A/B Compare"); // #17 (no period)
    addAndMakeVisible (abControl);
    copyButton.onClick = [this] { processor.abCopyToOther(); };
    copyButton.setTooltip (tidyTip ("Copy the current settings into the other A/B slot."));
    addAndMakeVisible (copyButton);

    settingsButton.onClick = [this] { showSettings (true); };
    addAndMakeVisible (settingsButton);

    // --- Preset browser (F2): ‹ name › -------------------------------------
    presetPrev.setButtonText (juce::String::charToString ((juce::juce_wchar) 0x2039)); // ‹
    presetNext.setButtonText (juce::String::charToString ((juce::juce_wchar) 0x203A)); // ›
    presetPrev.setComponentID ("presetnav");
    presetNext.setComponentID ("presetnav");
    presetName.setComponentID ("presetname");
    presetPrev.setTooltip ("Previous preset");
    presetNext.setTooltip ("Next preset");
    presetName.setTooltip ("Presets"); // short, no period (#12)
    // No requestDuck() here: the load path raises it from onAboutToLoad, which fires only once a
    // load has passed every check (ER-GUI-06). step() can land on a row whose file is unreadable
    // or not ours, and ducking for that refusal masked nothing while dry-filling real audio.
    // 0.9.9 (ADR-0055): the sweep and the refresh are the SUCCESS UI and now run on a load that
    // really happened, not on the click. A step that finds nothing loadable raises the warning
    // instead -- and, since `step` now skips unreadable rows, "nothing loadable" means the whole
    // list, not merely the next row.
    presetPrev.onClick = [this] { stepPreset (-1); };
    presetNext.onClick = [this] { stepPreset (+1); };
    presetName.onClick = [weak = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)]
    {
        // The component-owned closure can disappear during restore adoption.
        const auto safeThis = weak;
        if (safeThis != nullptr) safeThis->showPresetMenu();
    };
    addAndMakeVisible (presetPrev);
    addAndMakeVisible (presetNext);
    addAndMakeVisible (presetName);

    // Save-preset overlay (F2): a small glass panel with a name field.
    savePresetBackdrop.dropShadow = true;
    savePresetBackdrop.onDismiss = [this] { showSavePreset (false); };
    addChildComponent (savePresetBackdrop);
    saveError.setColour (juce::Label::textColourId, colours::warn);
    saveError.setFont (juce::Font (juce::FontOptions (12.0f)));
    savePresetBackdrop.addChildComponent (saveError);
    setupSaveHeading (saveTitle, "SAVE PRESET");
    savePresetBackdrop.addAndMakeVisible (saveTitle);
    saveNameEditor.setFont (juce::Font (juce::FontOptions (14.0f)));
    saveNameEditor.setColour (juce::TextEditor::backgroundColourId, colours::bg);
    saveNameEditor.setColour (juce::TextEditor::textColourId, colours::text);
    saveNameEditor.setColour (juce::TextEditor::outlineColourId, colours::outline);
    saveNameEditor.setColour (juce::TextEditor::focusedOutlineColourId, colours::accent.withAlpha (0.6f));
    saveNameEditor.setColour (juce::TextEditor::highlightColourId, colours::accent.withAlpha (0.3f));
    saveNameEditor.getProperties().set ("glow", true); // accent micro-glow border (#11)
    saveNameEditor.setSelectAllWhenFocused (true);
    saveNameEditor.onReturnKey = [this] { saveOkButton.triggerClick(); };
    saveNameEditor.onEscapeKey = [this] { if (! replacement) showSavePreset (false); };
    saveNameEditor.onTextChange = [this]
    {
        if (replacement && saveNameEditor.getText() != replacement->entered)
            finishReplacement (*replacement, false);
    };
    savePresetBackdrop.addAndMakeVisible (saveNameEditor);
    // ADR-0036 ROUND 27 (Devin R640). THE DIALOG CLOSES ON A SAVE, NOT ON A QUEUE.
    //
    // This used to be `if (saveUser (name)) { showSavePreset (false); ... }`, and `saveUser`
    // returned true for a save it had merely QUEUED behind an open user transaction -- so the
    // dialog closed, the user believed the preset was written, and the write's own failure (a
    // read-only preset folder, a full disk) was discarded by the deferred call. The completion
    // now carries the real answer and the dialog waits for it.
    //
    // `SafePointer` because the wait can outlive the editor: the deferred save runs at the next
    // safe boundary, and a host can close the plug-in window before that boundary arrives.
    //
    // ROUND 28b (Devin R405-406): ...AND THE COMPLETION HAS TO KNOW WHICH SAVE IT IS THE ANSWER TO.
    // `SafePointer` answers editor lifetime; `attempt` answers dialog identity, which is the
    // question a cancelled-then-reopened dialog asks (see `saveAttempt` in the header). The split
    // below is the owner's ruling made literal: the FILE half of the result is processed whatever
    // happened to the dialog -- the preset list and the dirty mark really did change, and hiding
    // that would be a second bug -- while every line that touches the dialog is inside the
    // identity check.
    saveOkButton.onClick = [this]
    {
        // Return posts a button click. An earlier queued confirmation may have
        // already completed and hidden the dialog before a repeat gets here.
        if (! savePresetBackdrop.isVisible() || replacement || ! saveOkButton.isEnabled()) return;
        auto plan = anamorph::PresetManager::inspectSave (saveNameEditor.getText());
        if (! anamorph::PresetManager::needsReplacement (plan))
        {
            submitSave (std::move (plan));
            return;
        }

        replacement = std::make_unique<Replacement> (*this, std::move (plan));
        showSaveControls (false);
        savePresetBackdrop.addAndMakeVisible (*replacement);
        resized();
       #if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CHOICE)
        replacement->replace.activateWindowsConfirmationChoice();
        replacement->cancel.activateWindowsConfirmationChoice();
       #endif
        replacement->replace.grabKeyboardFocus();
    };
    saveCancelButton.onClick = [this] { showSavePreset (false); };
    addSaveAction (savePresetBackdrop, saveOkButton);
    addSaveAction (savePresetBackdrop, saveCancelButton);

    undoButton.setButtonText (juce::String::charToString ((juce::juce_wchar) 0x21BA));
    redoButton.setButtonText (juce::String::charToString ((juce::juce_wchar) 0x21BB));
    undoButton.setComponentID ("icon"); // bigger, rotated glyph (#7)
    redoButton.setComponentID ("icon");
    undoButton.setTooltip ("Undo");
    redoButton.setTooltip ("Redo");
    undoButton.onClick = [weakThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)]
    {
        const auto safeThis = weakThis;
        if (safeThis == nullptr) return;
        safeThis->processor.undo();
        if (safeThis == nullptr) return;
        safeThis->knobSweepTime = 0.45;
        safeThis->refreshPresetDisplay();
    };
    redoButton.onClick = [weakThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)]
    {
        const auto safeThis = weakThis;
        if (safeThis == nullptr) return;
        safeThis->processor.redo();
        if (safeThis == nullptr) return;
        safeThis->knobSweepTime = 0.45;
        safeThis->refreshPresetDisplay();
    };
    addAndMakeVisible (undoButton);
    addAndMakeVisible (redoButton);

    setupToggleInternal (metersToggle, "", "Show level meters.", processor.getInternal().metersValue()); // #32, host-hidden
    metersToggle.setComponentID ("metersicon"); // level-meter glyph, not the word (#7)
    metersToggle.onClick = [this] { metersOn = metersToggle.getToggleState(); }; // visibility via layoutScopeArea (#2)

    setupToggle (advancedToggle, pid::advancedMode, "Adv", "Advanced mode"); // #17
    // Visibility BEFORE the resize (matching the constructor's order): setSize
    // notifies the host synchronously (childBoundsChanged -> resizeView), and a
    // host that paints inside that call must see a mode-consistent tree. The old
    // resize-first order exposed one torn frame per toggle: the new layout with
    // the OLD mode's visible-control set (the "controls jump/shake" glitch).
    advancedToggle.onClick = [this] { advanced = advancedToggle.getToggleState(); updateModeVisibility(); applyUiScale(); };

    setupToggle (bypassToggle, pid::bypass, "Bypass", {});
    bypassToggle.setComponentID ("bypass");

    // --- WIDEN module (the Simple-mode core) ---
    setupCombo (algorithmBox, pid::algorithm, "The stereo-widening algorithm."); // #4
    algorithmBox.onChange = [this] { knobSweepTime = 0.45; updateAlgoControls(); resized(); };
    algorithmLabel.setText ("WIDEN", juce::dontSendNotification);
    algorithmLabel.setJustificationType (juce::Justification::centredLeft);
    algorithmLabel.setColour (juce::Label::textColourId, colours::textDim);
    algorithmLabel.setFont (juce::Font (juce::FontOptions (11.0f)).withExtraKerningFactor (0.2f));
    addAndMakeVisible (algorithmLabel);

    algoOptLabel.setJustificationType (juce::Justification::centredLeft); // left-aligned with the combo (#13)
    algoOptLabel.setColour (juce::Label::textColourId, colours::textDim);
    algoOptLabel.setFont (juce::Font (juce::FontOptions (10.0f)).withExtraKerningFactor (0.18f));
    addAndMakeVisible (algoOptLabel);

    setupCombo (haasSideBox, pid::haasSide, "Which side the sound leans toward.");
    setupCombo (dimModeBox,  pid::dimMode,  "Voicing of the Dimensional widener."); // #5

    setupRotary (driveK,  driveL,  "Drive",  "Adds gentle saturation / density - 0 dB is clean");
    setupRotary (amountK, amountL, "Amount", "How much widening - 0% is fully transparent");
    setupRotary (widthK,  widthL,  "Width",  "Stereo width - 100% leaves the image unchanged");
    attachSlider (driveK, pid::drive);
    attachSlider (amountK, pid::amount);
    attachSlider (widthK, pid::width);

    setupRotary (haasDelayK,   haasDelayL,   "Delay",   "Short delay that creates the Haas stereo offset.");
    setupRotary (velvetK,      velvetL,      "Density", "How dense the velvet-noise diffusion is.");
    setupRotary (chorusRateK,  chorusRateL,  "Rate",    "Chorus modulation speed.");
    setupRotary (chorusDepthK, chorusDepthL, "Depth",   "Chorus modulation depth.");
    attachSlider (haasDelayK,   pid::haasDelay);
    attachSlider (velvetK,      pid::velvetDensity);
    attachSlider (chorusRateK,  pid::chorusRate);
    attachSlider (chorusDepthK, pid::chorusDepth);

    // --- OUTPUT module (Advanced, #24) ---
    outputModuleLabel.setText ("OUTPUT", juce::dontSendNotification);
    outputModuleLabel.setJustificationType (juce::Justification::centredLeft);
    outputModuleLabel.setColour (juce::Label::textColourId, colours::textDim);
    outputModuleLabel.setFont (juce::Font (juce::FontOptions (11.0f)).withExtraKerningFactor (0.2f));
    addAndMakeVisible (outputModuleLabel);

    setupRotary (mixK,        mixL,        "Mix",     "Dry / wet blend.");
    setupRotary (outputK,     outputL,     "Output",  "Output level.");
    setupRotary (outBalanceK, outBalanceL, "Balance", "Output left / right balance.");
    attachSlider (mixK,        pid::mix);
    attachSlider (outputK,     pid::outputGain);
    attachSlider (outBalanceK, pid::outputBalance);

    setupToggle (autoMatchToggle, pid::autoGainMatch, "Level Match",
                 "Match the processed loudness to the input so louder doesn't fool you.");
    applyGainButton.setButtonText ("Apply Gain");  // clearer label (0.6.12 #7)
    applyGainButton.setComponentID ("apply");
    applyGainButton.setTooltip (tidyTip ("Apply the matched gain to Output Gain"));
    applyGainButton.onClick = [this] { processor.applyAutoGain(); };
    addAndMakeVisible (applyGainButton);
    matchReadout.setJustificationType (juce::Justification::centredRight); // align with the Hz readout below (#11)
    matchReadout.setColour (juce::Label::textColourId, colours::textDim);
    matchReadout.setFont (juce::Font (juce::FontOptions (11.0f)));
    addAndMakeVisible (matchReadout);

    // Mono Maker now lives inside the Output module (#24).
    setupToggle (monoMakerToggle, pid::monoMakerOn, "Mono Maker",
                 "Collapse everything below the frequency to mono.");
    setupRotary (monoFreqK, monoFreqL, "Freq", "Mono Maker crossover frequency.");
    monoFreqK.setSliderStyle (juce::Slider::LinearHorizontal);
    monoFreqK.setTextBoxStyle (juce::Slider::TextBoxRight, false, 50, 18);
    // Right-justify the Hz readout (right edge lines up with the Level Match dB
    // above) and use a slightly smaller font for it (#11).
    for (auto* c : monoFreqK.getChildren())
        if (auto* lab = dynamic_cast<juce::Label*> (c))
        {
            lab->setJustificationType (juce::Justification::centredRight);
            lab->setFont (juce::Font (juce::FontOptions (11.0f)));
        }
    attachSlider (monoFreqK, pid::monoMakerFreq);

    // --- INPUT module (advanced) ---
    inputModuleLabel.setText ("INPUT", juce::dontSendNotification);
    inputModuleLabel.setJustificationType (juce::Justification::centredLeft);
    inputModuleLabel.setColour (juce::Label::textColourId, colours::textDim);
    inputModuleLabel.setFont (juce::Font (juce::FontOptions (11.0f)).withExtraKerningFactor (0.2f));
    addAndMakeVisible (inputModuleLabel);

    setupCombo (channelModeBox, pid::channelMode, "Use the full stereo input, or just one side.");
    channelModeBox.setLookAndFeel (&compactCombo); // smaller list (#12)
    passComboHoverThrough (channelModeBox); // setLookAndFeel rebuilt the label -> re-let hover through (recurring)
    channelModeLabel.setText ("Input Channel", juce::dontSendNotification);
    channelModeLabel.setColour (juce::Label::textColourId, colours::textDim);
    channelModeLabel.setFont (juce::Font (juce::FontOptions (11.0f)));
    addAndMakeVisible (channelModeLabel);

    setupCombo (soloBox, pid::solo, "Listen to just the Mid or just the Side of the input.");
    soloBox.setLookAndFeel (&compactCombo); // smaller list (#12)
    passComboHoverThrough (soloBox);
    soloLabel.setText ("M/S Solo", juce::dontSendNotification);
    soloLabel.setColour (juce::Label::textColourId, colours::textDim);
    soloLabel.setFont (juce::Font (juce::FontOptions (11.0f)));
    addAndMakeVisible (soloLabel);

    // Compact vertical toggles (pill on top, label centred below) so the Input
    // row labels always fit and never truncate (#11 / #14).
    const juce::String ph = juce::String::charToString ((juce::juce_wchar) 0x00F8);
    setupToggle (monoToggle, pid::monoSum, "Mono", "Sum to mono."); // #2
    setupToggle (swapToggle, pid::swap,    "Swap", "Swap the Left / Right channels, or Mid / Side when M/S is on."); // #3
    setupToggle (msToggle,   pid::msMode,  "M/S",  "M/S decoder: treat the input as Mid / Side and decode to Left / Right."); // #4
    msToggle.onClick = [this] { updateMsLabels(); };
    setupToggle (polLToggle, pid::polarityL, ph + " L", "Flip the polarity of the Left channel.");   // M/S-aware (#13)
    setupToggle (polRToggle, pid::polarityR, ph + " R", "Flip the polarity of the Right channel.");
    for (auto* t : { &monoToggle, &swapToggle, &msToggle, &polLToggle, &polRToggle })
        t->setComponentID ("vtoggle");

    setupRotary (balanceK, balanceL, "Balance", "Input balance: Left / Right (Mid / Side in M/S mode)."); // #12
    attachSlider (balanceK, pid::inputBalance);
    // M/S-aware value readout: shows L/R normally, M/S when the decoder is on (#12).
    balanceK.textFromValueFunction = [this] (double v) -> juce::String
    {
        const bool ms = msToggle.getToggleState();
        const float val = (float) v;
        if (std::abs (val) < 0.0005f) return "C";
        if (val < 0.0f) return juce::String (ms ? "M -" : "L -") + juce::String (-val * 100.0f, 1) + "%";
        return juce::String (ms ? "S " : "R ") + juce::String (val * 100.0f, 1) + "%";
    };
    balanceK.updateText();

    // --- MULTIBAND module (advanced): drag-to-split spectral band editor ---
    multibandLabel.setText ("MULTIBAND", juce::dontSendNotification);
    multibandLabel.setJustificationType (juce::Justification::centredLeft);
    multibandLabel.setColour (juce::Label::textColourId, colours::textDim);
    multibandLabel.setFont (juce::Font (juce::FontOptions (11.0f)).withExtraKerningFactor (0.2f));
    addAndMakeVisible (multibandLabel);

    setupToggle (mbEnableToggle, pid::mbEnable, "On", "Apply the per-band stereo widths to the sound");
    imager = std::make_unique<anamorph::gui::SpectrumImager> (processor.getEngine().getScopeBuffer(),
                                                              processor.getAPVTS());
    auto* const imagerProcessor = &processor;
    imager->setAnimationSource (processor.getInternal().animationsFloatPtr()); // host-hidden UI-anim flag
    // Per-control tooltips live in the imager; idle areas show none (0.6.10 #13).
    imager->setTooltip ({});
    // Momentary solo audition is a non-undoable engine override (#8); the split / width
    // lines travel on a reset / preset / A-B / undo via the shared sweep window (#1).
    imager->onSoloPreview      = [imagerProcessor] (int mask) { imagerProcessor->setSoloPreview (mask); };
    imager->onClearSoloPreview = [imagerProcessor] { imagerProcessor->clearSoloPreview(); };
    imager->onSweep            = [this] { if (uiAnimOn) knobSweepTime = 0.45; };
    // ADR-0053: a scroll over the multiband display names the split or the band it edits, so the
    // processor keeps the whole scroll as one undo step instead of one per notch.
    imager->onWheelStep        = [imagerProcessor] (const juce::AudioProcessorParameter* wheelParam)
                                 { imagerProcessor->setWheelStepKey (AnamorphAudioProcessor::wheelStepKeyFor (wheelParam)); };
    // ADR-0008 as amended (round 14): the imager's two unbracketed stores declare the parameters
    // they write as the user's own, so a pushed neighbour belongs to the step that moved it.
    // Round 15: with the value the store installed, because a spread that runs after the primary's
    // gesture has closed is past the snapshot that would otherwise have read it back.
    imager->onOwnedWrite       = [imagerProcessor] (const juce::AudioProcessorParameter* owned,
                                                     float was, float now)
                                 { imagerProcessor->noteOwnedParamWrite (owned, was, now); };
    // Round 19: and the refusal, which is the same sentence's other half -- a store that did not
    // stand states no endpoint, and the batch's close must not invent one from the live value.
    // A width gesture can be destroyed by a listener before its begin dispatch
    // reaches the processor listener. The mouse callback finishes the matching
    // close from its stack after that dispatch returns, when the editor (and
    // this callback's owning component) is already gone.
    imager->onOwnedRefused     = [imagerProcessor] (const juce::AudioProcessorParameter* refused)
                                 { imagerProcessor->noteOwnedParamRefused (refused); };
    // ADR-0008 round 24 (Devin R1092): and the LIFETIME of a multi-store user action, so the undo
    // poll cannot commit half a topology change when a host pumps the loop from the inner gesture
    // close in the middle of one.
    imager->onUserTransaction  = [imagerProcessor] (bool begin)
                                 { if (begin) imagerProcessor->beginUserTransaction();
                                   else       imagerProcessor->endUserTransaction(); };
    imager->isSweeping         = [this] { return uiAnimOn && knobSweepTime > 0.0; };
    addAndMakeVisible (*imager);

    // --- Overlays ---
    dimOverlay.setInterceptsMouseClicks (false, false);
    addChildComponent (dimOverlay);

    aboutBackdrop.aboutText = true;
    aboutBackdrop.lensFlare = true; // mouse-following anamorphic flare (#13)
    aboutBackdrop.onDismiss = [this] { showAbout (false); };
    addChildComponent (aboutBackdrop);
    aboutLink.setColour (juce::HyperlinkButton::textColourId, colours::accent);
    aboutLink.setFont (juce::Font (juce::FontOptions (13.0f)), false, juce::Justification::centredLeft);
    aboutLink.setJustificationType (juce::Justification::centredLeft);
    aboutLink.setTooltip (juce::String()); // no tooltip on the URL (#2)
    aboutBackdrop.addAndMakeVisible (aboutLink); // clickable www.rolly.tech

    settingsBackdrop.dropShadow = true; // soft feathered outer shadow (#14)
    settingsBackdrop.onDismiss = [this] { showSettings (false); };
    addChildComponent (settingsBackdrop);

    settingsTitle.setText ("SETTINGS", juce::dontSendNotification);
    settingsTitle.setColour (juce::Label::textColourId, colours::textDim);
    settingsTitle.setFont (juce::Font (juce::FontOptions (12.0f)).withExtraKerningFactor (0.2f));
    settingsBackdrop.addAndMakeVisible (settingsTitle);

    setupComboInternal (oversampleBox, { "Off (1x)", "2x", "4x", "8x" },
                        "Oversampling for the nonlinear stages - Off (1x) = no latency",
                        processor.getInternal().oversampleValue()); // host-hidden engine config
    oversampleLabel.setText ("Oversampling", juce::dontSendNotification);
    oversampleLabel.setColour (juce::Label::textColourId, colours::textDim);
    settingsBackdrop.addAndMakeVisible (oversampleLabel);
    settingsBackdrop.addAndMakeVisible (oversampleBox);

    // Whole-window scale (F4): vectors redraw at the new size, stays crisp.
    setupComboInternal (uiScaleBox, { "XS", "S", "M", "L", "XL" },
                        "UI scale - M is the original; everything scales in proportion",
                        processor.getInternal().uiScaleValue());
    uiScaleLabel.setText ("UI Scale", juce::dontSendNotification);
    uiScaleLabel.setColour (juce::Label::textColourId, colours::textDim);
    settingsBackdrop.addAndMakeVisible (uiScaleLabel);
    settingsBackdrop.addAndMakeVisible (uiScaleBox);

    // Scope Persistence is now a Settings bar (#21).
    persistLabel.setText ("Vectorscope Persistence", juce::dontSendNotification);
    persistLabel.setColour (juce::Label::textColourId, colours::textDim);
    settingsBackdrop.addAndMakeVisible (persistLabel);
    scopePersistK.setSliderStyle (juce::Slider::LinearHorizontal);
    scopePersistK.setColour (juce::Slider::textBoxTextColourId, colours::textDim);
    scopePersistK.setColour (juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
    scopePersistK.setTooltip (tidyTip ("Vectorscope afterglow time " // #5
                              + juce::String::charToString ((juce::juce_wchar) 0x2014)
                              + " longer trails fade more slowly."));
    scopePersistK.setRepaintsOnMouseActivity (true); // hover glow (#10)
    settingsBackdrop.addAndMakeVisible (scopePersistK);
    scopePersistK.setTextBoxStyle (juce::Slider::TextBoxRight, false, 52, 18); // box built with our LnF
    // Host-hidden: bind to InternalState (juce::Value), not the APVTS. Set the range first
    // so the bound value lands in [0,1]; tag the unit for the bare-number value box (#36).
    scopePersistK.setRange (0.0, 1.0, 0.001); // match the old parameter's step (#36)
    // The SliderAttachment used to supply the parameter's percentage formatter; restore
    // it here so the value box shows "50%" (not a raw decimal) and parses bare numbers (#36).
    scopePersistK.textFromValueFunction = [] (double v) { return juce::String (juce::roundToInt (v * 100.0)) + "%"; };
    scopePersistK.valueFromTextFunction = [] (const juce::String& t) { return t.removeCharacters ("% ").getDoubleValue() / 100.0; };
    scopePersistK.getValueObject().referTo (processor.getInternal().scopePersistValue());
    scopePersistK.getProperties().set ("unit", "pct");
    // attachSlider (which used to seed Knob::resetValue from the parameter default) is no
    // longer called, so set the double-click / Alt-click reset target explicitly (#7).
    scopePersistK.resetValue = 0.5;
    // ...and the eased reset sweep attachSlider also wired, so a double-click / Alt-click
    // reset animates like every other Knob (#7).
    scopePersistK.onSweep = [this] { if (uiAnimOn) { knobSweepTime = 0.45; scopePersistK.getProperties().set ("resetSweep", true); } };
    scopePersistK.onValueChange = [this] { applyScopePersist(); };
    // A sustained scroll of the Persistence bar reveals the window: the first notch arms a short
    // window, a SECOND notch inside it reveals (so a single notch never does), and a ~0.5 s dwell
    // holds it after the last notch. Drag is handled separately and is unchanged (#1).
    //
    // Round 30: a callback the knob raises on a standalone scroll, NOT a mouse listener. A
    // listener is called after the component's own handler for the same event
    // (`Component::internalMouseWheel`), which made the wheel register see one notch twice.
    scopePersistK.onStandaloneWheel = [this]
    {
        // `persistDragging` cannot be true here -- a scroll during any press is consumed by the
        // register before it reaches the knob's standalone tail -- and the test is kept because it
        // is what this rule MEANS, not because the routing happens to guarantee it today.
        if (persistDragging) return;
        if (persistScrollWindow > 0.0) persistRevealTimer = 0.5; // sustained -> reveal + dwell
        persistScrollWindow = 0.30;                              // (re)arm the recent-change window
    };
    // While dragging Persistence, fade the Settings overlay so the live vectorscope
    // behind it is visible (#9).
    scopePersistK.onDragStart = [this] { persistDragging = true; };
    scopePersistK.onDragEnd   = [this] { persistDragging = false; };

    tooltipsToggle.setButtonText ("Tooltips");
    tooltipsToggle.setTooltip (tidyTip ("Show these hover hints on every control."));
    settingsBackdrop.addAndMakeVisible (tooltipsToggle);
    tooltipsToggle.getToggleStateValue().referTo (processor.getInternal().tooltipsValue()); // host-hidden

    animToggle.setButtonText ("UI Animations");
    animToggle.setTooltip (tidyTip ("Smooth micro-animations on hovers, presses and switches")); // no F3 ref (#4)
    settingsBackdrop.addAndMakeVisible (animToggle);
    animToggle.getToggleStateValue().referTo (processor.getInternal().animationsValue()); // host-hidden
    // Adopt the new state IMMEDIATELY on click (not on the next 24 Hz tick): so
    // turning it ON makes uiAnimOn true before the next frame and the toggle's own
    // slide plays, while turning it OFF makes it false first so the toggle snaps --
    // the user feels the on/off difference on the switch itself (#1).
    animToggle.onClick = [this] { uiAnimOn = animToggle.getToggleState(); };

    // Initial cached view-state from the (recalled) parameters.
    advanced   = advancedToggle.getToggleState();
    metersOn   = metersToggle.getToggleState();
    tooltipsOn = tooltipsToggle.getToggleState();
    meterAnim  = metersOn ? 1.0f : 0.0f;
    levelMeter->setVisible (metersOn);

    // Components not built through the setup helpers still get micro-anims (F3).
    for (auto* c : std::initializer_list<juce::Component*> {
             &copyButton, &settingsButton, &undoButton, &redoButton, &applyGainButton,
             &presetPrev, &presetNext, &presetName,
             &scopePersistK, &tooltipsToggle, &animToggle, &abControl })
        registerAnimated (*c);

    // Glyphs, clipped text and a selected value cannot identify a control
    // on their own. Reuse the existing names independently of hover hints.
    titleButton.setTitle (processor.getName());
    abControl.setTitle (abControl.getTooltip());
    for (auto* button : { &presetPrev, &presetNext, &undoButton, &redoButton })
        button->setTitle (button->getTooltip());
    metersToggle.setTitle (metersToggle.getTooltip());
    mbEnableToggle.setTitle (multibandLabel.getText());
    oversampleBox.setTitle (oversampleLabel.getText());
    uiScaleBox.setTitle (uiScaleLabel.getText());
    scopePersistK.setTitle (persistLabel.getText());
    saveNameEditor.setTitle (saveTitle.getText());

    applyTooltipsEnabled();
    applyScopePersist();
    updateAlgoControls();
    updateMsLabels();
    updateModeVisibility();
    uiAnimOn = animToggle.getToggleState();
    setResizable (false, false);
    applyUiScale();               // sets the base size (mode-dependent height) + XS..XL scale
    refreshPresetDisplay();       // measure the laid-out slot before the first paint
    startTimerHz (24);
    // One vblank drives every per-frame animation: the meter reveal (#6) and the
    // micro-animations (F3); both early-out to a few compares when idle.
    meterVBlank = juce::VBlankAttachment (this, [this] (double t)
    {
        const double dt = juce::jlimit (0.0, 0.05, t - lastFrameTime);
        lastFrameTime = t;
        stepMeterReveal (dt);
        stepMicroAnims (dt);
    });
}

AnamorphAudioProcessorEditor::~AnamorphAudioProcessorEditor()
{
    // Detach before LookAndFeel/ValueBox teardown can destroy a drag scope.
    // An active event retains the record and closes only after its write returns.
    for (const auto& binding : knobBindings) binding->detach();
    // Release the per-frame callbacks FIRST, before anything they touch is torn down:
    // the VBlank lambda captures `this` and can trigger a repaint, so it must be stopped
    // before the timer / GL / look-and-feels go away (defensive editor-lifecycle hygiene).
    meterVBlank = {};
    stopTimer();
    openGLContext.detach();
    channelModeBox.setLookAndFeel (nullptr);
    soloBox.setLookAndFeel (nullptr);
    for (auto* box : { &algorithmBox, &haasSideBox, &dimModeBox })
        box->setLookAndFeel (nullptr); // detach simpleCombo before it's destroyed (#17)
    // Drop the pop-up hooks before anything else unwinds: a menu can still be on screen here (its
    // cancellation is asynchronous), and its window must not call back into a half-destroyed editor.
    for (auto* laf : { (anamorph::gui::AnamorphLookAndFeel*) &lnf,
                       (anamorph::gui::AnamorphLookAndFeel*) &compactCombo,
                       (anamorph::gui::AnamorphLookAndFeel*) &simpleCombo })
        laf->onPopupMenuWindowCreated = nullptr;
    // Cancel BEFORE forgetting them. `dismissOrphanedPopupMenus` cannot help here -- it runs off the
    // 24 Hz tick, which stopTimer() above has just ended, and it is conditional besides; a host
    // usually destroys a *visible* editor. A parented preset menu is cancelled by JUCE's own watcher
    // on this destruction (ModalItem::componentBeingDeleted fires for an ancestor too), but a
    // ComboBox / TextEditor drop-down is a desktop window that watcher never sees, so without this it
    // would outlive the editor exactly as the preset menu did before INC-010: floating over nothing,
    // still modal, still blocking every JUCE component in the process. The cancel is asynchronous, so
    // nothing re-enters this destructor; the listener removal below is what keeps the eventual
    // deletion from calling back into freed memory.
    dismissTrackedPopupMenus();
    for (auto& w : openMenus)
        if (auto* c = w.getComponent())
            c->removeComponentListener (this);
    openMenus.clearQuick();

    tooltips.setLookAndFeel (nullptr);
    setLookAndFeel (nullptr);
}

// ----------------------------------------------------------------------------
void AnamorphAudioProcessorEditor::setupRotary (juce::Slider& s, juce::Label& l,
                                                const juce::String& name, const juce::String& tip)
{
    s.setSliderStyle (juce::Slider::RotaryVerticalDrag);
    s.setColour (juce::Slider::textBoxTextColourId, colours::text);
    s.setColour (juce::Slider::textBoxHighlightColourId, colours::accent.withAlpha (0.30f));
    s.setColour (juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
    s.setTooltip (tidyTip (tip));
    s.setRepaintsOnMouseActivity (true); // hover glow (#10)
    addAndMakeVisible (s);
    // Create the value box AFTER parenting, so it's built with our LookAndFeel
    // (the draggable/raw-editing ValueBox) -- reparenting doesn't recreate it,
    // which is why drag/edit "didn't take" (feedback #28/#29).
    s.setTextBoxStyle (juce::Slider::TextBoxBelow, false, 80, 15);
    s.setTitle (name); // Reuse the visible caption for accessibility metadata.
    l.setText (name, juce::dontSendNotification);
    l.setJustificationType (juce::Justification::centred);
    l.setColour (juce::Label::textColourId, colours::textDim);
    l.setFont (juce::Font (juce::FontOptions (11.5f)));
    addAndMakeVisible (l);
    registerAnimated (s); // eased hover/press glow (F3)
}

AnamorphAudioProcessorEditor::AttachmentWitness*
AnamorphAudioProcessorEditor::makeWitness (const char* id)
{
    auto* p = processor.getAPVTS().getParameter (id);
    return p != nullptr ? writeWitnesses.add (new AttachmentWitness (processor, *p)) : nullptr;
}

void AnamorphAudioProcessorEditor::attachSlider (juce::Slider& s, const char* id)
{
    // ADR-0008 round 18: the witness straddles the attachment, so it can tell a user write (which
    // moves the parameter inside the attachment's own callback) from a host push (which moved it
    // before the control was touched at all). Registration ORDER is the whole mechanism.
    auto* p = processor.getAPVTS().getParameter (id);
    if (auto* knob = dynamic_cast<Knob*> (&s); knob != nullptr && p != nullptr)
    {
        knob->binding = anamorph::gui::KnobParameterBinding::create (processor, *p, s);
        knobBindings.push_back (knob->binding);
    }
    else
    {
        auto* w = makeWitness (id);
        if (w != nullptr) w->listenBefore (s);
        sliderAtts.add (new SliderAttachment (processor.getAPVTS(), id, s));
        if (w != nullptr) w->listenAfter (s);
    }
    if (auto* k = dynamic_cast<Knob*> (&s); k != nullptr && p != nullptr)
    {
        k->resetValue = p->getNormalisableRange().convertFrom0to1 (p->getDefaultValue()); // #6
        k->resetParam = p; // gesture-wrap resets so they land in undo/automation as ONE user edit
        k->owner      = &processor; // ADR-0053: a standalone scroll names the control it edits
        // A RESET (double-click / Option-click) sweeps the eased position (0.6.7 #21).
        // resetSweep lets that travel play even while the reset's mouse button is still
        // held (alt-click / a double-click's 2nd press); only flagged when animations
        // are on, so with them off the knob snaps exactly as before.
        k->onSweep = [this, k] { if (uiAnimOn) { knobSweepTime = 0.45; k->getProperties().set ("resetSweep", true); } };
    }

    // A TEXT-box value entry should also sweep, but a drag, the scroll wheel, and
    // host AUTOMATION must NOT: text entry is the only one of those that changes the
    // value while the control holds keyboard focus and the mouse is up (0.6.7 #21).
    if (! s.onValueChange)
        s.onValueChange = [this, &s] {
            if (uiAnimOn && ! s.isMouseButtonDown() && s.hasKeyboardFocus (true))
                knobSweepTime = 0.45;
        };

    // Tag the unit so the value box can show a bare number while editing (#36).
    const juce::String sid (id);
    juce::String unit;
    if      (sid == pid::drive || sid == pid::outputGain) unit = "db";
    else if (sid == pid::haasDelay) unit = "ms";
    else if (sid == pid::amount || sid == pid::velvetDensity || sid == pid::chorusDepth
          || sid == pid::width || sid == pid::mix
          || sid == pid::mbWidthLow || sid == pid::mbWidthMid || sid == pid::mbWidthHigh) unit = "pct";
    else if (sid == pid::monoMakerFreq || sid == pid::mbFreqLow || sid == pid::mbFreqHigh) unit = "hz";
    else if (sid == pid::inputBalance || sid == pid::outputBalance) unit = "bal";
    if (unit.isNotEmpty()) s.getProperties().set ("unit", unit);
}

// The combo's internal text label otherwise eats hover events over most of the
// box, so brightening only showed on the border/arrow. Let events fall through to
// the ComboBox so the whole control lights up. Must be re-applied after any
// setLookAndFeel(), which rebuilds the label fresh (recurring hover request).
void AnamorphAudioProcessorEditor::passComboHoverThrough (juce::ComboBox& box)
{
    for (auto* child : box.getChildren())
        if (dynamic_cast<juce::Label*> (child) != nullptr)
            child->setInterceptsMouseClicks (false, false);
}

void AnamorphAudioProcessorEditor::setupCombo (juce::ComboBox& box, const char* id, const juce::String& tip)
{
    // Choice params are custom RangedAudioParameter subclasses now, so read the item list
    // generically via getAllValueStrings() (works for any discrete parameter) instead of a
    // concrete AudioParameterChoice cast.
    if (auto* cp = processor.getAPVTS().getParameter (id))
    {
        box.setTitle (cp->getName (128));
        box.addItemList (cp->getAllValueStrings(), 1);
    }
    box.setTooltip (tidyTip (tip));
    box.setRepaintsOnMouseActivity (true); // hover feedback (#10)
    passComboHoverThrough (box);
    allCombos.add (&box); // timer drives the hover repaint (#20)
    addAndMakeVisible (box);
    auto* w = makeWitness (id);                       // ADR-0008 round 18, see `attachSlider`
    if (w != nullptr) w->listenBefore (box);
    comboAtts.add (new ComboBoxAttachment (processor.getAPVTS(), id, box));
    if (w != nullptr) w->listenAfter (box);
    registerAnimated (box); // eased hover lift (F3)
}

void AnamorphAudioProcessorEditor::setupToggle (juce::ToggleButton& t, const char* id,
                                                const juce::String& text, const juce::String& tip)
{
    t.setButtonText (text);
    if (tip.isNotEmpty()) t.setTooltip (tidyTip (tip));
    addAndMakeVisible (t);
    auto* w = makeWitness (id);                       // ADR-0008 round 18, see `attachSlider`
    if (w != nullptr) w->listenBefore (t);
    buttonAtts.add (new ButtonAttachment (processor.getAPVTS(), id, t));
    if (w != nullptr) w->listenAfter (t);
    registerAnimated (t); // eased switch slide + hover (F3)
}

// Same as setupCombo/setupToggle, but bound to a host-HIDDEN InternalState value via
// juce::Value (two-way) instead of an APVTS parameter -- for the Settings / view controls
// that must not appear in the host's parameter list. ComboBox IDs are 1-based, matching
// the InternalState convention (index + 1).
void AnamorphAudioProcessorEditor::setupComboInternal (juce::ComboBox& box, const juce::StringArray& items,
                                                       const juce::String& tip, juce::Value value)
{
    box.addItemList (items, 1);
    box.setTooltip (tidyTip (tip));
    box.setRepaintsOnMouseActivity (true);
    passComboHoverThrough (box);
    allCombos.add (&box);
    addAndMakeVisible (box);
    box.getSelectedIdAsValue().referTo (value);
    registerAnimated (box);
}

void AnamorphAudioProcessorEditor::setupToggleInternal (juce::ToggleButton& t, const juce::String& text,
                                                        const juce::String& tip, juce::Value value)
{
    t.setButtonText (text);
    if (tip.isNotEmpty()) t.setTooltip (tidyTip (tip));
    addAndMakeVisible (t);
    t.getToggleStateValue().referTo (value);
    registerAnimated (t);
}

void AnamorphAudioProcessorEditor::applyTooltipsEnabled()
{
    // ONE switch: GatedTooltipWindow::getTipFor returns nothing while tooltipsOn is false, and JUCE's
    // own state machine does the rest. The delay stays at the 600 ms the member is constructed with,
    // in both states -- the old `tooltipsOn ? 600 : 0x3fffffff` was a second encoding of the same off
    // state, and a dead one: millisecondsBeforeTipAppears is read on one branch only, already inside
    // `newTip.isNotEmpty()` (juce_TooltipWindow.cpp:251-257), which an empty tip never reaches.
    //
    // hideTip stays. The next timer tick would hide a tip already on screen anyway (the fast path
    // hides on an empty tip), but hiding here makes the transition immediate rather than up to one
    // tick late, which is what "switch it off" should mean.
    if (! tooltipsOn)
        tooltips.hideTip();
}

void AnamorphAudioProcessorEditor::applyScopePersist()
{
    // Remap so the new default 50% reproduces the old 60% afterglow (#21):
    // pow(0.5, 0.737) ~= 0.6, endpoints preserved.
    if (scope != nullptr)
        scope->setPersistence (std::pow ((float) scopePersistK.getValue(), 0.737f));
}

// ----------------------------------------------------------------------------
void AnamorphAudioProcessorEditor::updateAlgoControls()
{
    const int algo = algorithmBox.getSelectedItemIndex();

    // The bottom-right Widen slot hosts a DIFFERENT knob per algorithm (Haas
    // Delay <-> Velvet Density). When the algorithm swaps which knob lives there,
    // hand the OUTGOING knob's visual position to the INCOMING one so the slot's
    // knob sweeps continuously to its new value instead of teleporting (#8). The
    // Chorus layout has two knobs in that area and is deliberately left to their
    // own separate vpos registers (#8).
    auto getVp = [] (juce::Slider& s)
    {
        return (float) (double) s.getProperties().getWithDefault (
                   "vpos", (double) s.valueToProportionOfLength (s.getValue()));
    };
    float oldBR = -1.0f;
    if (algo != brPrevAlgo && brPrevAlgo >= 0)
    {
        if (haasDelayK.isVisible())    oldBR = getVp (haasDelayK);   // leaving Haas
        else if (velvetK.isVisible())  oldBR = getVp (velvetK);      // leaving Velvet
    }

    haasDelayK.setVisible (algo == 0);  haasDelayL.setVisible (algo == 0);
    velvetK.setVisible    (algo == 1);  velvetL.setVisible    (algo == 1);
    chorusRateK.setVisible (algo == 2); chorusRateL.setVisible (algo == 2);
    chorusDepthK.setVisible (algo == 2);chorusDepthL.setVisible (algo == 2);
    haasSideBox.setVisible (algo == 0);
    dimModeBox.setVisible  (algo == 3);

    if (oldBR >= 0.0f)
    {
        if (algo == 0)      haasDelayK.getProperties().set ("vpos", (double) oldBR); // -> Haas Delay
        else if (algo == 1) velvetK.getProperties().set ("vpos", (double) oldBR);    // -> Velvet Density
    }
    brPrevAlgo = algo;

    // Caption over the side/voicing combo (#9): one intuitive word per algorithm.
    algoOptLabel.setVisible (algo == 0 || algo == 3);
    algoOptLabel.setText (algo == 0 ? "FOCUS" : algo == 3 ? "STYLE" : juce::String(), // #13
                          juce::dontSendNotification);
}

void AnamorphAudioProcessorEditor::updateModeVisibility()
{
    juce::Component* adv[] = {
        &outputModuleLabel, &mixK, &mixL, &outputK, &outputL, &outBalanceK, &outBalanceL,
        &autoMatchToggle, &applyGainButton, &matchReadout, &monoMakerToggle, &monoFreqK, &monoFreqL,
        &inputModuleLabel, &channelModeBox, &channelModeLabel, &soloBox, &soloLabel,
        &monoToggle, &swapToggle, &msToggle, &polLToggle, &polRToggle, &balanceK, &balanceL,
        &multibandLabel, &mbEnableToggle
    };
    for (auto* c : adv) c->setVisible (advanced);
    if (imager) imager->setVisible (advanced);

    // The Widen fonts AND the Simple-mode combo LookAndFeel are applied inside resized() (see
    // applyWidenFonts), so they change in the SAME layout pass as the resize with no lag (#F/#4).

    updateAlgoControls();
    resized();
    repaint();
}

// Mode-dependent Widen fonts. Called at the START of resized() so that when the ADV toggle
// resizes the window the font sizes update in the very same layout pass -- no lag (#F).
void AnamorphAudioProcessorEditor::applyWidenFonts()
{
    const float widenLabelFont = advanced ? 11.5f : 15.0f;
    const float widenValueFont = advanced ? 12.0f : 14.5f;
    auto setValueFont = [] (juce::Slider& s, float size)
    {
        for (auto* c : s.getChildren())
            if (auto* l = dynamic_cast<juce::Label*> (c))
                l->setFont (juce::Font (juce::FontOptions (size)));
    };
    for (auto* l : { &driveL, &amountL, &widthL, &haasDelayL, &velvetL, &chorusRateL, &chorusDepthL })
        l->setFont (juce::Font (juce::FontOptions (widenLabelFont)));
    for (auto* k : { &driveK, &amountK, &widthK, &haasDelayK, &velvetK, &chorusRateK, &chorusDepthK })
        setValueFont (*k, widenValueFont);
    const auto capFont = juce::Font (juce::FontOptions (advanced ? 11.0f : 13.5f)).withExtraKerningFactor (0.2f);
    algorithmLabel.setFont (capFont);
    algoOptLabel.setFont (capFont);

    // The Widen combos (Algorithm + Style/Focus) get a larger-text LookAndFeel in Simple mode.
    // Swapping it here -- inside the resize pass -- keeps their text size changing in step with
    // the layout, not a frame later (0.6.17 #4). Only swap on a real mode change (the swap
    // rebuilds the combo's label, so it must not run every resized()).
    const int mode = advanced ? 1 : 0;
    if (comboFontMode != mode)
    {
        comboFontMode = mode;
        for (auto* box : { &algorithmBox, &haasSideBox, &dimModeBox })
        {
            box->setLookAndFeel (advanced ? nullptr : &simpleCombo);
            passComboHoverThrough (*box);
        }
    }
}

void AnamorphAudioProcessorEditor::updateMsLabels()
{
    msState = msToggle.getToggleState();
    const juce::String ph = juce::String::charToString ((juce::juce_wchar) 0x00F8);
    polLToggle.setButtonText (ph + (msState ? " M" : " L")); // ø M / ø L  (#13)
    polRToggle.setButtonText (ph + (msState ? " S" : " R")); // ø S / ø R
    polLToggle.setTooltip (msState ? "Flip the polarity of the Mid channel"  : "Flip the polarity of the Left channel");
    polRToggle.setTooltip (msState ? "Flip the polarity of the Side channel" : "Flip the polarity of the Right channel");
    balanceK.updateText(); // re-derive the L/R vs M/S balance readout (#12)
}

void AnamorphAudioProcessorEditor::showAbout (bool show)    { aboutBackdrop.setVisible (show);    if (show) { aboutBackdrop.toFront (false); resized(); } }
void AnamorphAudioProcessorEditor::mouseWheelMove (const juce::MouseEvent& e, const juce::MouseWheelDetails& w)
{
    // THE BACKSTOP FOR "THE PRESS DECIDES, NOT THE POINTER" (ADR-0053 round 29, owner decision).
    //
    // Knob, the value box and the multiband display each ask the register at the top of their own
    // wheel handler, which covers a pointer that has wandered onto ANOTHER CONTROL. It does not
    // cover a pointer that has wandered onto something that is not a control at all -- a caption, a
    // toggle, the panel background -- and that is most of this editor's surface. Those components
    // do not override `mouseWheelMove`, so `juce::Component`'s version walks the event up to the
    // nearest enabled ancestor (juce_Component.cpp:2381-2386) and it arrives HERE, at the top of
    // the tree, where it used to be dropped: the notch of a live drag, lost because the cursor was
    // over a label. Asking the register here catches every such path at the one place they all
    // converge, and costs a null check when no press is in flight.
    //
    // THE ONE COMPONENT THAT DOES NOT ARRIVE is `PopupShield`, whose `mouseWheelMove` is
    // deliberately empty because consuming the gesture IS its behaviour -- and a raised shield
    // means a pop-up menu owns the mouse, so there is no drag of ours for a notch to belong to.
    // ...AND `nullptr` FOR THE OWNER, because the editor holds no presses of its own: it is here
    // only to answer for the events that reach it, never to take a notch.
    // ...AND THAT IS ALL THIS HANDLER DOES SINCE ROUND 30. The Persistence-reveal branch that used
    // to sit here has moved to `scopePersistK.onStandaloneWheel`, because reaching it required the
    // editor to be a `MouseListener` on that bar -- and a listener is offered the event a SECOND
    // time, after the bar's own handler has already offered it to the register. See
    // `Knob::onStandaloneWheel`.
    (void) anamorph::gui::wheelTakenByAnyPress (*this, nullptr, e, w);
}

// A PopupMenu window has just been constructed through one of our look-and-feels. Track it and
// raise the shield. The window reports here from its own constructor (juce_PopupMenu.cpp:530), i.e.
// before any click can reach it, so the shield is always up first.
void AnamorphAudioProcessorEditor::notePopupMenuOpened (juce::Component& menuWindow)
{
    openMenus.addIfNotAlreadyThere (juce::Component::SafePointer<juce::Component> (&menuWindow));
    menuWindow.addComponentListener (this);   // componentBeingDeleted -> lower the shield promptly
    refreshPopupShield();
}

// The single place the shield's visibility is decided. Called when a menu opens, when one is
// destroyed, and once per editor tick as a backstop -- a shield stuck visible would make the whole
// editor unclickable, so it is worth costing a pointer scan at 24 Hz to guarantee it cannot happen.
void AnamorphAudioProcessorEditor::refreshPopupShield()
{
    for (int i = openMenus.size(); --i >= 0;)
        if (openMenus.getReference (i).getComponent() == nullptr)
            openMenus.remove (i);            // SafePointer nulls itself if a listener ever missed one

    const bool wanted = ! openMenus.isEmpty() || presetMenusOpen > 0;
    if (wanted == shieldRaised)
        return;
    shieldRaised = wanted;

    // Calibrate the foreground test at the one instant we KNOW the user is working in this editor:
    // a pop-up has just opened, which only a click on one of our controls can do. If the process is
    // the foreground application then, it is a process that CAN be foreground, so a later `false`
    // means the user switched away. If it is not foreground even now, the test carries no
    // information here and dismissOrphanedPopupMenus must not act on it -- see the argument there.
    if (wanted)
        popupOpenedWhileForeground = juce::Process::isForegroundProcess();

    // Raise = re-order, then intercept. The order is NOT what protects hover: the re-order's fake
    // mouse move is asynchronous (Component::sendFakeMouseMove -> triggerAsyncUpdate,
    // juce_MouseInputSourceImpl.h:449-451), so it is dispatched well after the interception flag has
    // flipped -- as is the move JUCE itself fires from the menu's setVisible (juce_PopupMenu.cpp:
    // 2290). Neither can strip hover: by dispatch time the menu is modal, and internalMouseEnter/Exit
    // early-return for every blocked component, while this editor derives hover geometrically rather
    // than from enter/exit. The full argument is on PopupShield in the header. Lowering needs no
    // re-order at all.
    if (wanted)
        popupShield.toFront (false);          // in front of the Settings/About backdrop too, and
                                              // BEFORE a parented menu is added (appended in front)
    popupShield.setInterceptsMouseClicks (wanted, false);

    // Wake the micro-anim driver for one pass on both edges -- a pop-up appearing or vanishing is
    // the one moment the hover picture changes without the cursor moving, so it is the moment the
    // driver must be guaranteed to run. It sits after the `wanted == shieldRaised` return because
    // only edges need it, and it is the :1488 precedent (un-settle re-opens the gate for one pass;
    // the ease then keeps anyMotion true until it converges, so one nudge drains a whole transition).
    //
    // Be precise about what this is NOT: the occlusion term does not require it. Both S11 early
    // returns are prefixed by `! mouseInside` (:1596, :1620), and with the cursor outside the editor
    // `over` is already false with or without cursorIsOverOpenPopup() -- so a change of answer can
    // never need a pass the gate is refusing to run. What it DOES buy is measured: microSettled is a
    // MOTION latch (:1772), equally true with hovA parked at 0.0 and at 1.0, so a cursor that leaves
    // the editor inside one 16.7 ms sample seals the gate on a widget still at full brightness.
    // Opening a menu then drains that residue (measured 1.000 -> 0.022) where without this line it
    // stays lit (0.990 -> 0.990). That seal is a separate, pre-existing defect and this does not fix
    // it in general -- it only stops a pop-up being drawn over a stale highlight.
    microSettled = false;
}

// Is the cursor inside a pop-up this editor has open? Then it is NOT over whatever this editor
// draws underneath, and nothing under there may read as hovered (0.9.4).
//
// Hover here is derived GEOMETRICALLY -- getMouseXYRelative() is `getLocalPoint (nullptr,
// Desktop::getMousePositionFloat())` (juce_Component.cpp:3280-3283), a pure coordinate transform of
// the OS cursor with no hit test in it. That is the 0.6.1 stuck-hover fix and it is still the right
// design, but a coordinate transform cannot represent occlusion: a drop-down is a separate desktop
// window stacked on top, and the controls it covers keep containing the cursor exactly as before, so
// they light up while the pointer is provably on the menu. This is the missing term, and it is the
// ONLY thing here that consults anything but geometry -- it too is geometry, just measured against
// the pop-up instead of against the control.
//
// Deliberately NOT Component::isMouseOver / componentUnderMouse / reallyContains: those are the
// enter/exit machinery 0.6.1 moved away from, isMouseOver returns a frozen cached flag off the
// message thread, and reallyContains ends in a per-platform z-order syscall -- 44 of them per vblank
// on the path S11/H15 exists to keep quiet. And NOT the process-global modal stack: that would make
// this editor's hover a function of another instance's menu, or of the host's own dialogs.
//
// Scope is exactly the pop-ups this editor owns, which is what `shieldRaised` already means, so the
// idle cost is one bool test. Bounds are re-read per call, never cached: a menu that scrolls
// re-bounds itself after construction (juce_PopupMenu.cpp resizeToBestWindowPos). Anything it cannot
// find, it treats as absent -- the failure direction is normal hover, never a frozen one.
bool AnamorphAudioProcessorEditor::cursorIsOverOpenPopup() const
{
    if (! shieldRaised)
        return false;                         // nothing of ours is on screen; the common case

    const auto cursorPos = juce::Desktop::getMousePosition();

    // The drop-downs: free-standing desktop windows that reported through the look-and-feel.
    for (const auto& w : openMenus)
        if (auto* menuWindow = w.getComponent())
            if (menuWindow->isShowing() && menuWindow->getScreenBounds().contains (cursorPos))
                return true;

    // The preset menu: never reaches that hook (its look-and-feel is null at construction), but
    // INC-010 made it an editor CHILD, and "modal child of mine" identifies it exactly -- the same
    // test dismissTrackedPopupMenus already uses at :1191-1193, for the same reason.
    if (presetMenusOpen > 0)
        for (auto* child : getChildren())
            if (child->isCurrentlyModal (false) && child->isShowing()
                && child->getScreenBounds().contains (cursorPos))
                return true;

    return false;
}

// The overlay panel the cursor is inside, or nullptr (KI-024).
//
// Same defect as the drop-down one and a different occluder, so it needs a different SHAPE of
// answer. A pop-up is a window on top of the whole editor: if the cursor is in it, nothing this
// editor draws is under the cursor, and one per-frame bool settles every widget. An overlay is an
// editor CHILD that covers the editor *except its own contents* -- the Settings panel's own combos
// and switches must keep hovering while a knob behind the dim must not -- so the per-frame part can
// only find the overlay; `occludes()` finishes it per widget.
//
// WHAT COUNTS AS AN OVERLAY IS DERIVED, NOT LISTED, so a panel added later is covered without
// touching this function. Three properties, and each of them is load-bearing:
//   * an editor CHILD -- an overlay is drawn by this editor, which is what makes "except its own
//     contents" expressible at all;
//   * VISIBLE, and scanned FRONT-TO-BACK so the topmost one wins when two are up;
//   * it TAKES THE POINTER: `getInterceptsMouseClicks`. This is the discriminator, and it is why
//     `dimOverlay` is correctly NOT an overlay here. The Bypass dim paints over the editor at 40 %
//     and is `setInterceptsMouseClicks (false, false)` (:557), so every control under it stays live
//     and stays the thing the pointer is on -- suppressing its hover would be a regression, not a
//     fix. It is also the one whose bounds are NOT the full editor (`withTrimmedTop (46)`, :2178),
//     which is why this tests containment rather than assuming the geometries match.
//
// `popupShield` is skipped, and that exclusion is the reason this is not simply "anything that eats
// the click". The shield paints NOTHING; it exists to absorb the dismissing click while a menu is
// open. Treating it as an overlay would darken every control in the editor for the whole time any
// menu is up -- including the box that owns the open list, and `presetName` under its own menu --
// which is the coarse behaviour the 0.9.4 round measured, rejected and recorded. The occlusion a
// menu really does cause is already answered, more precisely, by cursorIsOverOpenPopup().
juce::Component* AnamorphAudioProcessorEditor::cursorOverlay() const
{
    const auto p = getMouseXYRelative();

    for (int i = getNumChildComponents(); --i >= 0;)     // front-most first
    {
        auto* c = getChildComponent (i);
        if (c == &popupShield || ! c->isVisible())
            continue;

        bool clicks = false, viaChildren = false;
        c->getInterceptsMouseClicks (clicks, viaChildren);
        if (clicks && c->getBounds().contains (p))
            return c;
    }
    return nullptr;
}

// A drop-down must not outlive the editor being taken off screen. JUCE already guarantees that for a
// menu it can see: ModalComponentManager::ModalItem is a ComponentMovementWatcher on the modal
// component, and it cancels the moment `! component->isShowing()`
// (juce_ModalComponentManager.cpp:60-68). The watcher registers on the component AND its ancestors,
// so the preset menu -- an editor CHILD since INC-010 -- is cancelled for free when the editor is
// hidden. A ComboBox or TextEditor drop-down is a free-standing DESKTOP window with no ancestor in
// common, so the watcher only ever sees the menu's own visibility, which a host hiding the editor
// does not touch; MenuWindow::windowIsStillValid does not help either, since it compares two
// WeakReferences to the target control that both stay valid across a hide
// (juce_PopupMenu.cpp:860-870). The menu is then stranded: still modal, still a floating always-on-
// top window over a plug-in view that is gone (INC-010's reported symptom, fixed there only for the
// preset menu), still blocking every JUCE component in the process, and holding the shield up so
// that a re-shown editor spends its first click dismissing it.
//
// So do for those windows exactly what JUCE's watcher does for a parented one: same trigger
// (isShowing), same action (cancel with result 0). exitModalState is the very call ModalItem::cancel
// ends in, and it self-guards on isCurrentlyModal, so a window that is already on its way out is a
// no-op. Deletion stays asynchronous, and componentBeingDeleted lowers the shield when it lands.
// NOT PopupMenu::dismissAllActiveMenus(): that is process-global and would close another instance's
// menu -- the objection that ruled it out in INC-010.
// Cancel every pop-up this editor owns. It takes two passes because no single hook sees both kinds:
// `openMenus` holds the ComboBox / TextEditor windows that reported through the look-and-feel, and a
// preset menu never reaches that hook -- but it IS an editor child (INC-010 parented it), and
// "modal child of mine" identifies it exactly, because nothing else this editor owns ever enters a
// modal state. exitModalState is the call ModalItem::cancel itself ends in; it self-guards on
// isCurrentlyModal, so anything already on its way out is a no-op, and deletion stays asynchronous,
// which is why this is safe to call from the destructor.
//
// PopupMenu::dismissAllActiveMenus() is not used here, because it is process-global and would close
// another instance's menu (the INC-010 objection). That is a statement about THIS function, not an
// invariant of the destructor path: our cancel is asynchronous, so ComboBox::menuActive is still set
// when the member combo boxes are destroyed after the destructor body, and ~ComboBox -> hidePopup()
// calls dismissAllActiveMenus itself (juce_ComboBox.cpp:509-516). That is pre-existing JUCE
// behaviour we cannot opt out of, and it is bounded -- only one menu can be modal per process. It
// also covers only the combo case: ~TextEditor has no equivalent, which is one reason the cancel
// below is load-bearing rather than belt-and-braces.
void AnamorphAudioProcessorEditor::dismissTrackedPopupMenus()
{
    for (auto& w : openMenus)
        if (auto* menuWindow = w.getComponent())
            menuWindow->exitModalState (0);   // cancel, exactly as a dismissing click would

    for (auto* child : getChildren())
        if (child->isCurrentlyModal (false))
            child->exitModalState (0);
}

// The two inline text edits whose focus loss APPLIES what is typed, ended here with the Escape
// outcome instead. Both are correct to commit on a real click-away; neither is correct to commit
// because this editor released the focus itself.
//
//  * SpectrumImager's crossover-frequency chip -- `freqEditor->onFocusLost` runs commitFreqEditor,
//    which writes the parameter inside a change gesture and nudges the neighbouring splits through
//    projectGaps. A half-typed number would land in the host's automation and undo history.
//  * A slider's value box -- createSliderTextBox builds it with
//    `setEditable (false, editable, /* lossOfFocusDiscardsChanges */ false)`, so Label's own
//    focus-loss path takes textEditorReturnKeyPressed. hideEditor (true) is exactly what
//    Label::textEditorEscapeKeyPressed ends in, so this is the Escape behaviour, not a new one.
//
// `saveNameEditor` is deliberately NOT in this list: it has no focus-loss handler, so its text
// simply stays put across the switch -- which is what INC-011 requires. The dynamic_cast reaches
// only a focused editor owned by a Label under THIS editor, so nothing else can be caught by it.
void AnamorphAudioProcessorEditor::cancelInlineTextEdits()
{
    if (imager != nullptr)
        imager->cancelInlineEdit();

    if (auto* focused = juce::Component::getCurrentlyFocusedComponent())
        if (isParentOf (focused))
            if (auto* valueBox = dynamic_cast<juce::Label*> (focused->getParentComponent()))
                valueBox->hideEditor (true);   // discard, exactly as Escape does
}

// A pop-up belongs to an editor that is on screen in a foreground application. Lose either and it is
// stranded, so cancel it. Two ways that happens, and JUCE covers neither:
//
//  * HIDDEN EDITOR. ModalComponentManager::ModalItem is a ComponentMovementWatcher on the modal
//    component and cancels the moment `! component->isShowing()`
//    (juce_ModalComponentManager.cpp:60-68). It registers on the component AND its ancestors, so the
//    parented preset menu is cancelled for free -- but a ComboBox / TextEditor drop-down is a
//    free-standing DESKTOP window with no ancestor in common with us, so the watcher only ever sees
//    the menu's own visibility, which hiding the editor does not touch. MenuWindow::windowIsStillValid
//    is no backstop either: it compares two WeakReferences to the still-alive target control
//    (juce_PopupMenu.cpp:860-870).
//  * BACKGROUND APPLICATION. JUCE does dismiss a menu on an app switch, but only with the cursor OFF
//    it: MouseSourceState::checkButtonState gates that branch on `! reallyContained`
//    (juce_PopupMenu.cpp:1647-1654). Cmd-Tab / Alt-Tab away with the pointer resting on a menu item
//    and the menu simply stays -- a live, always-on-top, still-modal strip belonging to a plug-in
//    that is no longer in front, and clicking an item pulls that window back to the foreground.
//
// Process::isForegroundProcess() is only HALF of JUCE's own test for that
// (doesAnyJuceCompHaveFocus, juce_PopupMenu.cpp:948-951); the other half,
// detail::WindowingHelpers::isEmbeddedInForegroundProcess, is what covers a plug-in whose editor
// lives in a window owned by a DIFFERENT process -- and it is internal to the module, so we cannot
// call it. That case is not exotic and it is not about the format: whether a plug-in runs inside the
// host's process is the HOST's choice (Bitwig gives every plug-in its own helper process; bridged
// and sandboxed hosting does the same elsewhere), so a plain VST3 hits it. There the process is
// never the foreground application, and using the half-test alone would cancel every menu within one
// tick of it opening -- the controls would be unusable with the mouse.
//
// So the half-test is used only where it means something, decided by the editor itself rather than
// assumed: `popupOpenedWhileForeground` records what it read at the moment a pop-up opened, which is
// necessarily a moment the user was clicking one of our controls. True => this process does go
// foreground, so a later false is a genuine app switch. False => it never will here, and a false now
// says nothing, so we leave the menu alone and JUCE's own dismissal (which still fires whenever the
// pointer is off the menu) remains the only cover in that hosting mode -- exactly the pre-0.9.3
// position, never worse. The hidden-editor half below is unaffected and stays unconditional.
void AnamorphAudioProcessorEditor::dismissOrphanedPopupMenus()
{
    if (openMenus.isEmpty() && presetMenusOpen == 0)
        return;

    const bool switchedAway = popupOpenedWhileForeground && ! juce::Process::isForegroundProcess();
    if (isShowing() && ! switchedAway)
        return;

    // The focus work is for the APPLICATION SWITCH only; the hidden-editor branch skips it on
    // purpose. What it answers is PopupMenuCompletionCallback::modalStateFinished restoring the
    // pre-menu focus when the modal state ends -- `topLevel->toFront (true)` on whatever holds the
    // focus, then grabKeyboardFocus (juce_PopupMenu.cpp:2331-2352). In a plug-in that top level is
    // the host's own window, so after the user has Cmd-Tabbed away it hauls the DAW in front of the
    // application they switched to and takes their next keystrokes with it: the exact symptom this
    // dismissal exists to prevent, happening without a click. JUCE suppresses the restore for its
    // OWN app-change dismissal by setting PopupMenuSettings::menuWasHiddenBecauseOfAppChange, which
    // is file-static and unreachable from here (:61) -- but the restore reads the focus LIVE, via
    // Component::getCurrentlyFocusedComponent() at completion time rather than a value captured when
    // the menu opened, so releasing ours first makes the whole branch a no-op.
    //
    // A merely HIDDEN editor has none of that: the window being re-fronted is the one the user is
    // still working in, so there is nothing to steal focus from and nothing to suppress. Releasing
    // focus there was pure cost -- a re-shown Save Preset dialog came back with its name field
    // unfocused (the KI-009 class of symptom, and focusSaveNameField is not re-armed by a re-show),
    // and an in-progress inline edit was discarded for no reason. Cancelling the stranded pop-up
    // itself stays unconditional; only the focus handling is scoped.
    //
    // Scoped in the other sense too: Component::giveAwayKeyboardFocus is guarded by
    // hasKeyboardFocus (true), so it can only release focus THIS editor or one of its children
    // actually holds -- a second instance's focus is untouched. And a menu dismissed while the
    // editor is active and in front still restores focus exactly as JUCE intends.
    //
    // Releasing focus is not free, either, and an earlier revision of this comment claimed it was on
    // the strength of a sweep that covered only PluginEditor.{h,cpp}. Two inline text edits in src/
    // treat losing focus as "the user clicked away" and APPLY what is in the box -- right for a
    // click, wrong for a release the editor decides on because the user is no longer looking. Park
    // both first, with the Escape outcome rather than the Return one, so leaving the application
    // cannot write a half-typed value THROUGH THIS PATH.
    // Scope, corrected 2026-08-31 (ER-GUI-02) -- the promise is narrower than the earlier
    // "can never" read: this is the only call site of cancelInlineTextEdits(), and it sits behind
    // the switchedAway branch, which is itself behind this function's "no pop-up open -> return"
    // guard and is inert on Linux/X11 (KI-019's write-once foreground latch) and in out-of-process
    // hosting. Narrowing the wording is deliberate and the code is NOT to be widened to match the
    // old claim: a general "leaving the application never writes a half-typed value" guarantee is
    // not reachable at this layer, and the published documents (CHANGELOG [0.9.3], TESTING.md)
    // already describe the behaviour correctly.
    if (switchedAway)
    {
        cancelInlineTextEdits();
        giveAwayKeyboardFocus();
    }

    dismissTrackedPopupMenus();
}

void AnamorphAudioProcessorEditor::componentBeingDeleted (juce::Component& c)
{
    openMenus.removeIf ([&c] (const juce::Component::SafePointer<juce::Component>& w)
                        { return w.getComponent() == &c; });
    refreshPopupShield();
}

void AnamorphAudioProcessorEditor::showSettings (bool show)
{
    if (show)
    {
        // Fully reset the see-through state so opening Settings never flashes
        // transparent from a stale reveal/scroll timer (#8).
        persistDragging = false;
        persistHold = 0;
        persistScrollWindow = 0.0;
        persistRevealTimer = 0.0;
        settingsBackdrop.reveal = 0.0f;
    }
    settingsBackdrop.setVisible (show);
    if (show) { settingsBackdrop.toFront (false); resized(); }
}

// ----------------------------------------------------------------------------
// The value box behind a knob holds a host change GESTURE open for the whole
// press (LookAndFeel.cpp, ValueBox). If the release is never delivered -- the
// button let go over the host window or the desktop, where the OS routes it to
// no JUCE peer -- the gesture stays open and pollUndoCoalesce commits nothing
// while openGestures > 0, so the next edits fold into one coarse undo step
// instead of their own. Measured before this existed: after an undelivered
// release, a complete separate edit left canUndo() false.
//
// Clearing the paint flag was already done here; it was never enough, because
// `animated` holds the SLIDER and the gesture lives one level down in a type
// local to LookAndFeel.cpp. anamorph::gui::DragGestureOwner is the named handle
// that closes that gap. Both are done in one pass so a stuck press cannot leave
// the glow and the gesture in different states.
//
// SCOPE: all three platforms. The macOS residual this paragraph used to record --
// the caller's predicate being inert there, because JUCE's realtime modifier query
// returns cached button state (KI-013) -- was closed in round 4 by giving the
// predicate a different SIGNAL rather than a different sweep:
// anamorph::gui::anyPhysicalMouseButtonDown() reads +[NSEvent pressedMouseButtons]
// on macOS and forwards to JUCE elsewhere. KI-028 and KI-013 are both RESOLVED
// (docs/KNOWN_ISSUES.md); State test 23 pins the macOS half, under #if JUCE_MAC
// and run by the macOS CI job.
void AnamorphAudioProcessorEditor::abortAbandonedDragGestures()
{
    for (const auto& w : animated)
    {
        if ((bool) w.comp->getProperties().getWithDefault ("dragging", false))
        {
            w.comp->getProperties().set ("dragging", false);
            w.comp->repaint();
        }
        for (int i = 0; i < w.comp->getNumChildComponents(); ++i)
            if (auto* owner = dynamic_cast<anamorph::gui::DragGestureOwner*> (w.comp->getChildComponent (i)))
                owner->abortDragGesture();
    }
}

void AnamorphAudioProcessorEditor::timerCallback()
{
    // Backstop for the pop-up shield, scoped to `openMenus`: componentBeingDeleted already lowers
    // the shield the instant a menu window dies, and this only guarantees that a MISSED such
    // notification cannot leave it up, because a stuck shield would make the editor unclickable.
    // It does not -- and need not -- reconcile presetMenusOpen, which is not notification-driven:
    // showPresetMenu always adds at least three items (the FACTORY section header plus Save/Load
    // Preset, all unconditional), so PopupMenu::createWindow can never return null for it, which is
    // the one path on which showMenuAsync drops the callback without invoking it. The decrement in
    // that callback therefore always runs. Costs a scan of an almost-always-empty array.
    //
    // The tick is also what notices a pop-up outliving its owner's right to it -- the editor going
    // off screen, or the application going to the background. Neither produces a notification we
    // could listen for instead: an ancestor's setVisible, a peer change and a minimise all end at
    // `isShowing()` without touching the menu, and an app switch is a process-level fact with no
    // Component event at all. The same scan that is already here reads both, and in both cases the
    // user is looking elsewhere, so the latency is invisible.
    dismissOrphanedPopupMenus();
    refreshPopupShield();

    const juce::Component::SafePointer<AnamorphAudioProcessorEditor> scaleAlive (this);
    // Sync cached view-state with the (possibly externally changed) parameters.
    if (advancedToggle.getToggleState() != advanced)
    {
        advanced = advancedToggle.getToggleState();
        updateModeVisibility();      // visibility first -- see advancedToggle.onClick
        applyUiScale();              // then resize for / against the Multiband bar (#2)
        if (scaleAlive == nullptr) return; // a synchronous host resize can close the editor
    }
    if (metersToggle.getToggleState() != metersOn)
        metersOn = metersToggle.getToggleState(); // layoutScopeArea owns visibility (#2)
    if (tooltipsToggle.getToggleState() != tooltipsOn)
    {
        tooltipsOn = tooltipsToggle.getToggleState();
        applyTooltipsEnabled();
    }
    if (msToggle.getToggleState() != msState) // external / preset / automation change (#12/#13)
        updateMsLabels();

    // ROUND 27 — THE A/B LETTER IS THE ONE INDICATOR WITH NO OTHER WAY BACK. Found by this round's
    // sibling audit of the round-25 deferral, not by a review finding. `ABControl::paint` reads
    // `processor.abActiveSlot()` live, and the only repaints it ever gets are its own hover/exit
    // handlers and the editor-wide `repaint()` in its click handler — which runs BEFORE a DEFERRED
    // `abToggle` has executed. Every other post-command read in this editor is re-run from this
    // tick (the preset name and dirty dot at `refreshPresetDisplay`, the undo/redo enablement
    // below), so it is stale for at most one period; this one had no such path at all, and after a
    // deferred toggle the letter kept showing the outgoing slot until the pointer happened to
    // cross it. One comparison per tick, repainting only when the slot really moved — the same
    // shape as the three reconciliations above it.
    if (const int slot = processor.abActiveSlot(); slot != lastAbSlot)
    {
        lastAbSlot = slot;
        abControl.repaint();
    }

    uiAnimOn = animToggle.getToggleState(); // micro-anims follow the Settings switch (F3)

    // Whole-window scale: follow the parameter (Settings combo, state recall, F4).
    if (uiScaleBox.getSelectedItemIndex() != lastScaleIdx)
    {
        applyUiScale();
        if (scaleAlive == nullptr) return;
    }

    refreshPresetDisplay(); // preset name + dirty dot track outside edits (F2)

    // Drive combo hover from the actual cursor position so exactly ONE box is ever
    // lit and a stale highlight always clears -- the enter/exit events through the
    // child label were unreliable (sometimes stuck on, sometimes never lit) (#20).
    // Wave 4 pre-gate (the S11 idiom): every box lies inside the editor bounds,
    // so with the cursor outside (or the editor unseen) no box can contain it --
    // the per-box queries then only need to run while a stale highlight is
    // still lit, to clear it exactly as before.
    const bool comboCursorInside = isShowing()
                                && getLocalBounds().contains (getMouseXYRelative());
    if (comboCursorInside || comboHoverLit)
    {
        // Occlusion is ANDed into the ANSWER, never into the pre-gate above -- see the placement
        // rule on PopupShield in the header. refreshPopupShield() ran at the top of this tick, so
        // `shieldRaised` (which the query short-circuits on) is already current.
        const bool cursorOverPopup = cursorIsOverOpenPopup();
        auto* const overlay = cursorOverlay();          // per widget below, not per frame (KI-024)
        bool anyLit = false;
        for (auto* box : allCombos)
        {
            const bool hov = ! cursorOverPopup
                           && ! occludes (overlay, box)
                           && box->isShowing()
                           && box->getLocalBounds().contains (box->getMouseXYRelative());
            if ((bool) box->getProperties().getWithDefault ("hov", false) != hov)
            {
                box->getProperties().set ("hov", hov);
                box->repaint();
            }
            anyLit = anyLit || hov;
        }
        comboHoverLit = anyLit;
    }

    // (The level-meter reveal animation itself runs per display frame in
    //  stepMeterReveal, driven by the vblank attachment -- #6.)

    // Settings overlay becomes see-through (panel + dim only; the bar stays
    // opaque) while the Persistence bar is dragged -- shorter, gentler reveal (#26).
    // A short hold delay before revealing means a double-click-to-reset no longer
    // flashes the window transparent then opaque (#7).
    if (settingsBackdrop.isVisible())
    {
        constexpr double dt = 1.0 / 24.0;
        // Drag reveal: normally waits a short anti-flicker hold (so a double-click
        // reset doesn't flash). BUT if the window is ALREADY see-through (e.g. from a
        // recent scroll), grabbing the bar keeps it transparent IMMEDIATELY and holds
        // it there until release -- no recover-then-retransparent flicker (#3).
        const bool alreadyRevealed = settingsBackdrop.reveal > 0.5f;
        persistHold = persistDragging ? persistHold + 1 : 0;
        const bool dragReveal = persistDragging && (persistHold >= 4 || alreadyRevealed);
        // Scroll / type reveal: sustained change, then a ~0.5 s dwell after stopping (#1).
        if (persistScrollWindow > 0.0) persistScrollWindow -= dt;
        if (persistRevealTimer  > 0.0) persistRevealTimer  -= dt;
        const bool scrollReveal = (persistRevealTimer > 0.0) && ! persistDragging;

        const float revTarget = (dragReveal || scrollReveal) ? 1.0f : 0.0f;
        if (std::abs (settingsBackdrop.reveal - revTarget) > 0.004f)
        {
            settingsBackdrop.reveal += (revTarget - settingsBackdrop.reveal) * 0.45f;
            // Snap exactly onto the target when close: otherwise reveal settles at
            // ~0.004 and panelA stays < 1, drawing the FADED panel style instead of
            // the glass one after the bar restores (#10).
            if (std::abs (settingsBackdrop.reveal - revTarget) <= 0.004f)
                settingsBackdrop.reveal = revTarget;
            settingsBackdrop.repaint();
        }
    }

    if (dimOverlay.isVisible() != bypassToggle.getToggleState())
    {
        dimOverlay.setVisible (bypassToggle.getToggleState());
        if (dimOverlay.isVisible()) dimOverlay.toFront (false);
    }

    // Adoption may synchronously notify a host which closes this editor (NR-025).
    // Keep the guard on this call's stack; the processor still finishes its work.
    const juce::Component::SafePointer<AnamorphAudioProcessorEditor> timerAlive (this);
    processor.pollUndoCoalesceFromTimer(); // fold settled sound edits into undo steps (#10-12)
                                           // ...through the door that never blocks (ADR-0036 round 21)
    if (timerAlive == nullptr) return;
    undoButton.setEnabled (processor.canUndo());
    redoButton.setEnabled (processor.canRedo());
    // Wave 4: re-format the readout only when the raw published float changed.
    // Bitwise compare (not ==): a NaN would otherwise read as "unchanged" and
    // freeze the readout on the previous value.
    const float matchDb = processor.getEngine().getMatchGainDb();
    if (std::memcmp (&matchDb, &shownMatchGainDb, sizeof (matchDb)) != 0)
    {
        shownMatchGainDb = matchDb;
        matchReadout.setText (juce::String (matchDb, 1) + " dB", juce::dontSendNotification);
    }

    // Release-outside safety net (0.8.12): if a mouseUp is delivered OUTSIDE the plugin window
    // (released over the host / desktop) JUCE may never route it here, so a control can stay
    // logically pressed. JUCE's cached button state stays stale-"down" too, so gate on it first
    // (cheap, no syscall) and only when it says a button is held do we ask the OS for the REAL
    // state via getCurrentModifiersRealtime() -- which also REFRESHES the cached state, so after
    // one reconcile tick the gate goes quiet by itself. If the button is actually up, reconcile
    // the drag state we own: clear the knob value-box "dragging" flag, drop the Persistence-bar drag,
    // and cancel a stuck Multiband drag. During a real drag the button is genuinely down, so this
    // block is inert.
    // The second half asks the OS, not JUCE's cache. On macOS JUCE's realtime
    // query refreshes only the KEYBOARD flags and returns cached mouse buttons,
    // so this predicate used to be permanently false there -- KI-013, and the
    // reason KI-028's sweep below never ran on macOS.
    // anamorph::gui::anyPhysicalMouseButtonDown() forwards to JUCE everywhere it
    // is already authoritative and calls +[NSEvent pressedMouseButtons] on macOS.
    if (juce::Component::isMouseButtonDownAnywhere()
        && ! anamorph::gui::anyPhysicalMouseButtonDown())
    {
        abortAbandonedDragGestures();
        persistDragging = false;
        if (imager) imager->cancelActiveDrag();
        // Wake the micro-anim driver for one pass so the stale press GLOW (actA) eases out.
        // Ordering subtlety: with the cursor outside and the glow settled at full press, the
        // realtime query above just flipped isMouseButtonDownAnywhere() false -- which would
        // SEAL stepMicroAnims' idle gate (mouseInside false, no button, settled, generations
        // unchanged) before its widget loop ever saw the release, leaving the knob lit until
        // the cursor re-enters. Un-settling re-opens the gate for exactly one pass; the loop
        // then eases actA/hovA down (repainting only as values move, like any normal release)
        // and re-settles, so every idle gate closes again by itself.
        microSettled = false;
    }
}

// Vsync-stepped meter reveal: the 0.5.9 exponential ease (factor 0.55 per
// 1/24 s, time-corrected to whatever the display rate is) -- the prettier curve
// the user preferred (#1). Stateless, so it always converges and can never stall
// part-open (#2). Follows the UI-animation switch: off = snap instantly (#9).
void AnamorphAudioProcessorEditor::stepMeterReveal (double dt)
{
    const float target = metersOn ? 1.0f : 0.0f;
    const float diff = std::abs (meterAnim - target);
    if (diff < 1.0e-4f)
    {
        if (diff > 0.0f) { meterAnim = target; layoutScopeArea(); } // one final snap
        return; // idle otherwise
    }

    if (uiAnimOn)
        meterAnim += (target - meterAnim) * (1.0f - (float) std::pow (0.45, dt * 24.0));
    else
        meterAnim = target;

    if (std::abs (meterAnim - target) < 0.01f)
        meterAnim = target;
    layoutScopeArea();
}

void AnamorphAudioProcessorEditor::registerAnimated (juce::Component& c)
{
    for (const auto& w : animated)
        if (w.comp == &c)
            return;

    AnimatedWidget w;
    w.comp   = &c;
    w.slider = dynamic_cast<juce::Slider*> (&c);        // resolve the type ONCE here
    w.toggle = dynamic_cast<juce::ToggleButton*> (&c);  // (S11), not per display frame
    animated.add (w);

    // Seed the eased properties so they ALWAYS exist: the LookAndFeel then reads a
    // real eased value rather than ever falling back to the binary state (the
    // fallback/property swap is what let a click flicker), and a toggle that loads
    // in the ON state eases correctly from its real position on the first click
    // instead of snapping (#1).
    auto& p = c.getProperties();
    p.set ("hovA", 0.0);
    p.set ("actA", 0.0);
    if (w.toggle != nullptr)
        p.set ("onA", w.toggle->getToggleState() ? 1.0 : 0.0);
}

// Micro-animation driver (F3): eases per-component "hovA" (hover), "actA"
// (press), "onA" (toggle position) and "vpos" (knob value travel) properties
// every display frame; the LookAndFeel blends its glows/lifts/knob angle with
// them. Fast in, gentler out -- the Apple-feel non-linearity -- and when the
// Settings switch is off the rates snap to 1 so everything behaves exactly as
// before. Idle cost is a handful of compares per control; repaints only fire
// while a value is actually moving.
void AnamorphAudioProcessorEditor::stepMicroAnims (double dt)
{
    static const juce::Identifier hovA ("hovA"), actA ("actA"), onA ("onA"), vpos ("vpos");

    // ADR-0055 (0.9.9): the `PRESET UNREADABLE` state expires on the frame clock, so it lasts the
    // same wall time whatever the display rate, and `refreshPresetDisplay` puts the real preset
    // name back on the next 24 Hz tick.
    //
    // IT IS DECREMENTED HERE, ABOVE THE IDLE GATE, AND `knobSweepTime` IS NOT -- deliberately,
    // because the two timers need different things from this function. A sweep EASES widgets, so
    // it needs the pass below to run and is therefore one of the conditions that hold the gate
    // open. The warning moves nothing here: it is a single text state read by `timerCallback`'s
    // unconditional `refreshPresetDisplay`, which the gate does not guard. Left below the gate it
    // simply STOPPED -- a refused load changes no generation and lights no widget, so a cursor
    // outside the editor with nothing else animating sealed the gate on the very next frame and
    // `PRESET UNREADABLE` stayed in the top bar until some unrelated animation happened to wake
    // the pass. Putting `presetWarnTime` into the gate conditions instead would fix that too, at
    // the cost of running the whole 44-widget poll for 1.5 s to animate nothing.
    if (presetWarnTime > 0.0) presetWarnTime -= dt;

    // --- S11 idle gate -------------------------------------------------------
    // The per-widget poll exists because enter/exit events were unreliable (the
    // 0.6.1 stuck-hover fix), so it must keep evaluating whenever the mouse
    // could interact or anything can still move. It is skipped ONLY when every
    // input is provably static: cursor outside the editor (all hover targets 0),
    // no mouse button held anywhere (no press/drag state), no sweep window open,
    // the previous pass moved nothing AND left nothing lit, and no tracked slider
    // value or toggle state changed since that pass -- the fingerprint below hashes them all
    // through the registration-cached pointers, so host automation, undo/redo
    // and session restores re-arm the full poll on the very same frame. Any
    // uncertainty fails open into polling.
    //
    // `microSettled` was the whole of "nothing can move" and was not enough (KI-025). It is a
    // MOTION latch -- true whenever the last pass wrote nothing -- so it reads identically with a
    // control's hovA parked at 0.0 and at 1.0. A cursor that left the editor inside one 16.7 ms
    // sample therefore sealed the gate on a control still at FULL brightness, and nothing re-opened
    // it until the cursor came back. `microLit` is the missing half: with the cursor outside and no
    // button held, hovA and actA both REST at 0, so a non-zero one proves the editor is not yet in
    // the state this gate is about to assume. It costs one compare per widget inside a loop that is
    // already running, and it cannot keep the gate open by itself because stepVal now converges.
    const bool mouseInside = isShowing()
                          && getLocalBounds().contains (getMouseXYRelative());

    // Generation pre-gate (H15, Wave 2): with the cursor outside, no button held,
    // no sweep and the previous pass settled AND dark, the ONLY thing that can still
    // move a tracked widget is a value change -- and every path that can deliver one with
    // the mouse outside bumps a generation: host automation / undo / redo / preset
    // / A-B apply notify the sound-param listener (soundParamGen); host-automated
    // Bypass notifies the view watcher (viewParamGen); the two-way-bound Settings
    // values (incl. a session restore of them) bump InternalState's generation. A
    // silent host session restore moves NO widget by design (attachments are not
    // notified; controls resync on editor open), so it needs no signal. Only when
    // a generation moved does the FNV fingerprint below re-run -- previously it
    // hashed every tracked widget's virtual getValue() at 60 Hz forever, which was
    // 68-87 % of the idle editor profile. Behaviourally class A: the same frames
    // repaint, the same passes run, only provably-static polling is skipped.
    const juce::uint32 sGen = processor.soundGeneration();
    const juce::uint32 vGen = processor.viewGeneration();
    const juce::uint32 iGen = processor.getInternal().generation();
    if (! mouseInside
        && ! juce::Component::isMouseButtonDownAnywhere()
        && knobSweepTime <= 0.0
        && microSettled
        && ! microLit
        && sGen == microSoundGen && vGen == microViewGen && iGen == microInternalGen)
        return;
    microSoundGen = sGen; microViewGen = vGen; microInternalGen = iGen;

    juce::uint64 probe = 14695981039346656037ULL;              // FNV-1a over the tracked inputs
    for (const auto& w : animated)
    {
        juce::uint64 v;
        if (w.slider != nullptr)
        {
            const double d = w.slider->getValue();
            std::memcpy (&v, &d, sizeof (v));
        }
        else if (w.toggle != nullptr)
            v = w.toggle->getToggleState() ? 2u : 3u;
        else
            continue;
        probe = (probe ^ v) * 1099511628211ULL;
    }
    if (! mouseInside
        && ! juce::Component::isMouseButtonDownAnywhere()
        && knobSweepTime <= 0.0
        && microSettled
        && ! microLit
        && probe == microProbe)
        return;
    microProbe = probe;
    bool anyMotion = false;
    bool anyLit    = false;

    // Exponential ease-out follows (non-linear, the curve the toggle slide used
    // and the user liked). Hover/press eased a touch more deliberately so the
    // highlight transition clearly reads as an animation, not a snap (#4); the
    // toggle slide keeps its liked timing (#1).
    const float rIn  = uiAnimOn ? 1.0f - std::exp (-(float) dt / 0.075f) : 1.0f;
    const float rOut = uiAnimOn ? 1.0f - std::exp (-(float) dt / 0.150f) : 1.0f;
    const float rAct = uiAnimOn ? 1.0f - std::exp (-(float) dt / 0.045f) : 1.0f;
    const float rOn  = uiAnimOn ? 1.0f - std::exp (-(float) dt / 0.055f) : 1.0f;
    const float rPos = uiAnimOn ? 1.0f - std::exp (-(float) dt / 0.090f) : 1.0f;

    // Knob/slider position only EASES while a sweep window is open (preset / A-B /
    // undo / algorithm change); outside it, a value jump from the scroll wheel or
    // host automation snaps instantly so it never lags or misleads (#3).
    if (knobSweepTime > 0.0) knobSweepTime -= dt;
    const bool sweeping = uiAnimOn && knobSweepTime > 0.0;

    // Release-outside safety net (0.8.12): the REAL OS button state, queried lazily -- only if a
    // slider actually reports held below (never during hover / idle), and at most once per call.
    // A press released OUTSIDE the plugin window leaves isMouseButtonDown() / "dragging" stale-
    // true until JUCE sees another event; ANDing the glow with the real state clears it. A fresh
    // query (not a cached flag) means a genuine press still lights instantly -- no onset lag.
    // Occluding pop-up: asked ONCE per pass, and only here -- after both early returns, so the
    // sealed idle path is provably unchanged, and before the loop, so all 44 widgets share the
    // answer. It is ANDed into `over` below, never into `mouseInside` above; the placement rule and
    // why it matters are on PopupShield in the header.
    const bool cursorOverPopup = cursorIsOverOpenPopup();

    // Occluding overlay: found once per pass like the pop-up above, but it cannot be APPLIED once
    // per pass -- an overlay covers the editor except its own contents, so the per-widget half is
    // `occludes()` in the loop (KI-024).
    auto* const overlay = cursorOverlay();

    int realDownCached = -1;
    auto physicalButtonDown = [&realDownCached]
    {
        if (realDownCached < 0)
            realDownCached = anamorph::gui::anyPhysicalMouseButtonDown() ? 1 : 0;
        return realDownCached == 1;
    };

    for (const auto& w : animated)
    {
        juce::Component* const c = w.comp;
        auto& props = c->getProperties();

        // Hover is hit-tested against the live cursor rather than read from
        // enter/exit events: those fire unreliably across clicks, relayouts and
        // pop-ups, which is what made a click occasionally flicker (#10). With
        // the cursor outside the editor no descendant can contain it, so the
        // editor-level test above stands in for the per-widget query (S11) --
        // the same result, 1 desktop mouse query per frame instead of 44.
        // Containment is necessary but not sufficient: a control still contains the cursor while a
        // drop-down covers it, so the pop-up term removes what geometry alone cannot (0.9.4).
        const bool over = mouseInside
                        && ! cursorOverPopup
                        && ! occludes (overlay, c)
                        && c->isShowing()
                        && c->getLocalBounds().contains (c->getMouseXYRelative());
        float hovT = over ? 1.0f : 0.0f;
        float actT = -1.0f, onT = -1.0f;

        // The animated properties are SEEDED at registration (registerAnimated),
        // so the default here is only a fallback; it must NOT be the target, or
        // the very first transition starts already-arrived and never plays -- the
        // bug that made the switch animation vanish last version (#1).
        // IT MUST REACH THE TARGET, not merely approach it (KI-025). The old form returned false
        // once the step fell under the write threshold, which stopped the write but left the value
        // SHORT -- an exponential ease never arrives, so `hovA` parked at ~0.014 and reported itself
        // settled. Invisible on its own, but "settled" is now half of the idle gate's seal test, and
        // a value that is settled-but-not-zero would keep the gate open for ever and undo the very
        // optimisation this change has to preserve. The landing test that does it was ALREADY here:
        // `|next - target| < 0.004f`. What had to go is the second test beside it, which measured
        // the STEP (`|next - curr| < 0.0015f`) -- a step is proportional to dt, so on a short frame
        // every step is small and that test read "barely moved" as "nearly finished", landing a fade
        // that had barely begun. At dt == 0 it snapped every property of every widget in one pass,
        // and dt == 0 is reachable: the vblank clamps `jlimit (0.0, 0.05, ...)` at the TOP only.
        // The surviving test cannot do that, because |next - target| = |curr - target| * (1 - rate):
        // a shorter frame drives (1 - rate) toward 1 and makes it STRICTER, never looser: the jump is
        // under 0.004 by construction, from at most 0.0122 away (dt at the 50 ms clamp, fastest tau,
        // 0.004 / (1 - rate); 0.004 exactly at dt == 0). It also makes the fade frame-rate
        // independent -- 0.83 s on a 30, 60, 120 or 240 Hz display, where the step form ran 0.67 s at
        // 60 Hz and 0.44 s at 240 (measured).
        //
        // Do NOT add a `next == curr -> return false` write-skip for the dt == 0 case. Returning
        // false clears `changed`, hence `anyMotion`, hence `microSettled` -- and `anyLit` below
        // deliberately does not count `onA`, so one zero-length frame during a host-automated toggle
        // slide would seal the idle gate on a half-slid switch and freeze it there. Writing the
        // unchanged value costs one repaint on a frame that has no duration, and only while a
        // transition is in flight; an arrived property returns on the line above.
        auto stepVal = [&props] (const juce::Identifier& key, float target, float up, float down) -> bool
        {
            const float curr = (float) (double) props.getWithDefault (key, 0.0);
            if (juce::exactlyEqual (curr, target)) return false;    // already arrived; exact by design
            float next = curr + (target - curr) * (target > curr ? up : down);
            if (std::abs (next - target) < 0.004f) next = target;   // last sliver of DISTANCE: land it
            props.set (key, juce::jlimit (0.0f, 1.0f, next));
            return true;
        };

        if (auto* s = w.slider)
        {
            const bool buttonHeld = (s->isMouseButtonDown()
                                  || (bool) props.getWithDefault ("dragging", false))
                                  && physicalButtonDown(); // release-outside safety net (0.8.12)
            actT = buttonHeld ? 1.0f : 0.0f;

            // ROTARY knobs AND LINEAR sliders ease their drawn position toward the
            // live value, so a preset / A-B switch SWEEPS them instead of teleporting
            // (#5/#7). While the user turns the control, snap so it stays 1:1 (no
            // lag). vpos is kept current at rest so there's a real "from" position to
            // ease out of the instant the value jumps. A RESET (double-click /
            // alt-click) must sweep even while the button is still physically held,
            // so it opts out of the button-down snap until its travel converges.
            const bool resetSweep = (bool) props.getWithDefault ("resetSweep", false);
            const float realPos = (float) s->valueToProportionOfLength (s->getValue());
            const float curr = (float) (double) props.getWithDefault (vpos, (double) realPos);
            const bool snapPos = (buttonHeld && ! resetSweep) || ! sweeping;
            float vp = snapPos ? realPos : curr + (realPos - curr) * rPos;
            if (std::abs (vp - realPos) < 0.0015f)
            {
                vp = realPos;
                if (resetSweep) props.set ("resetSweep", false); // travel finished
            }
            if (std::abs (vp - curr) > 0.0004f) c->repaint();
            anyMotion |= std::abs (vp - curr) > 0.0f; // still travelling (sub-repaint drift included)
            props.set (vpos, vp);
        }
        else if (auto* t = w.toggle)
            onT = t->getToggleState() ? 1.0f : 0.0f;

        bool changed = stepVal (hovA, hovT, rIn, rOut);
        if (actT >= 0.0f) changed = stepVal (actA, actT, rAct, rOut) || changed;
        if (onT  >= 0.0f) changed = stepVal (onA,  onT,  rOn,  rOn)  || changed;
        if (changed) c->repaint();
        anyMotion |= changed;

        // Is anything still GLOWING? hovA and actA both rest at 0 once the cursor is outside and no
        // button is held -- the two conditions the gate already requires -- so a non-zero one means
        // the editor is not in the state the gate is about to assume it is in. `onA` is deliberately
        // NOT counted: a switch that is ON rests at 1, and reading that as "lit" would keep the gate
        // open for ever on any preset with a toggle enabled. `vpos` likewise rests at the knob's own
        // position and is stepped separately above.
        anyLit = anyLit
              || (double) props.getWithDefault (hovA, 0.0) > 0.0
              || (double) props.getWithDefault (actA, 0.0) > 0.0;
    }

    microSettled = ! anyMotion;
    microLit     = anyLit;
}

// Whole-window scale (F4): the layout stays at its logical 940x720 and a plain
// transform scales the editor; every control is vector-drawn, so the result is
// crisp at any step and the composition cannot drift. The wrapper resizes the
// host window from the transformed bounds automatically. Applied as a single
// instant step -- a resize doesn't want an animation (#3).
void AnamorphAudioProcessorEditor::applyUiScale()
{
    static constexpr float scales[] = { 0.75f, 0.85f, 1.0f, 1.25f, 1.5f };
    const int idx = juce::jlimit (0, 4, uiScaleBox.getSelectedItemIndex());
    lastScaleIdx = idx;

    // Advanced extends the window downward for the full-width Multiband bar instead
    // of compressing the scope (0.6.7 #2). The base (unscaled) size depends on the
    // mode; the XS..XL transform scales it, COMPOSED with the host's display/DPI
    // scale so the user scale and the host DPI cooperate instead of overwriting each
    // other (the Windows window-size bug). hostScale is 1.0 unless the host set it.
    const juce::Component::SafePointer<AnamorphAudioProcessorEditor> scaleAlive (this);
    setSize (kWidth, advanced ? kAdvHeight : kHeight);
    if (scaleAlive == nullptr) return;
    setTransform (juce::AffineTransform::scale (hostScale * scales[idx]));
    if (scaleAlive == nullptr) return;
    if (openGLContext.isAttached())
        openGLContext.triggerRepaint();
}

// The host calls this with its display/DPI scale (notably Windows hosts on a
// scaled display). JUCE's default would overwrite our transform with scale(newScale)
// and so wipe out the user's UI-Scale choice; instead we remember it and re-apply
// the COMPOSED transform, so DPI and the UI scale multiply correctly (#window-size).
void AnamorphAudioProcessorEditor::setScaleFactor (float newScale)
{
    hostScale = (newScale > 0.0f) ? newScale : 1.0f;
    applyUiScale();
}

// ----------------------------------------------------------------------------
//  Preset browser (F2)
// ----------------------------------------------------------------------------
namespace
{
    // Pixel width of a string in a font, via GlyphArrangement (no deprecated API).
    static float textWidth (const juce::Font& f, const juce::String& s)
    {
        if (s.isEmpty()) return 0.0f;
        juce::GlyphArrangement ga;
        ga.addLineOfText (f, s, 0.0f, 0.0f);
        return ga.getBoundingBox (0, -1, true).getWidth();
    }

    // Pro Tools-style track-name abbreviation: keep each word's first letter, drop
    // the vowels from the rest ("Drum" -> "Drm", "Stereo" -> "Stro"), so a long
    // preset name still reads when the slot is narrow (#7).
    static juce::String abbreviate (const juce::String& name)
    {
        auto words = juce::StringArray::fromTokens (name, " ", "");
        juce::String out;
        for (const auto& word : words)
        {
            if (word.isEmpty()) continue;
            if (out.isNotEmpty()) out << ' ';
            out << word[0];
            for (int i = 1; i < word.length(); ++i)
                if (! juce::String ("aeiouAEIOU").containsChar (word[i]))
                    out << word[i];
        }
        return out;
    }
}

void AnamorphAudioProcessorEditor::refreshPresetDisplay()
{
    auto& pm = processor.getPresets();

    // Wave 4: the shaping below (GlyphArrangement measurement, abbreviation,
    // clip loop) is a pure function of these three inputs; skip it on the
    // 24 Hz tick unless one of them actually changed.
    const juce::String liveName  = pm.currentName();
    const bool         liveDirty = pm.isDirty();
    // ADR-0055 (0.9.9): a FOURTH input, so the gate stays a pure function of everything the slot
    // shows. Without it the warning would either never appear (the name has not changed) or never
    // clear (nor has it changed back).
    const bool         liveWarn  = presetWarnTime > 0.0;
    if (liveName == presetShownName
        && liveDirty == presetShownDirty
        && liveWarn == presetShownWarn
        && presetName.getWidth() == presetShownWidth)
        return;
    presetShownName  = liveName;
    presetShownDirty = liveDirty;
    presetShownWarn  = liveWarn;
    presetShownWidth = presetName.getWidth();

    // The warning owns the slot while it lasts, and it owns it INSTEAD of the name rather than
    // beside it: the message is what the user needs, and the slot is too narrow to carry both.
    // `AnamorphLookAndFeel::drawButtonText` reads this property for the colour -- the same
    // property idiom the hover animations use -- so nothing else in the button changes.
    presetName.getProperties().set ("warn", liveWarn);
    if (liveWarn)
    {
        presetName.setButtonText ("PRESET UNREADABLE");
        presetName.setTitle (presetName.getButtonText());
        presetName.repaint();
        return;
    }
    presetName.repaint();

    // A small asterisk marks an edited preset -- lighter than the old bullet (#6).
    const juce::String marker = pm.isDirty() ? " *" : juce::String();

    const juce::Font font (juce::FontOptions (13.0f)); // matches the presetname button font
    const float avail = (float) presetName.getWidth() - 12.0f - textWidth (font, marker);

    // An EMPTY preset name is a real state, not a bug: a pre-0.6.4 A/B slot carries no preset of
    // its own (readSlot leaves its name empty by the "absence means default" rule), and switching
    // into one pushes that empty name through applyStateSet. Rendering it verbatim would leave the
    // top bar an unlabelled clickable region, so the DISPLAY substitutes a placeholder.
    //
    // Display only, and deliberately here rather than in PresetManager::currentName(): that
    // accessor feeds `presetName` in getStateInformation (the serialized field) and pre-fills the
    // Save Preset field, so a placeholder there would be written into the session and offered as a
    // preset file name. The stored name stays "", the identity stays `unknown`, and currentIndex()
    // still ticks nothing -- state test 5 pins all three, so this cannot drift into the model.
    juce::String name = pm.currentName().isNotEmpty() ? pm.currentName()
                                                      : juce::String ("No Preset");
    presetName.setTitle (name + marker);
    if (textWidth (font, name) > avail)
    {
        name = abbreviate (name);                      // consonant skeleton (#7)
        while (name.isNotEmpty() && textWidth (font, name) > avail)
            name = name.dropLastCharacters (1);        // hard-clip if still too wide
    }

    const juce::String shown = name + marker;
    if (presetName.getButtonText() != shown)
        presetName.setButtonText (shown);
}

// ADR-0055 (0.9.9). THE ONE PLACE A PRESET LOAD IS ANSWERED.
//
// Before this round only the chooser path had a completion at all, and its failure arm was
// `if (! ok) return;` -- so a refused file looked exactly like a click the plug-in had ignored.
// The menu row and the prev/next buttons had no result to answer with: they were `void`, and the
// sweep ran on the CLICK, which meant a refused load still animated the knobs for 0.45 s towards a
// sound that had not changed.
//
// Both halves are now the same statement. Success is the sweep; failure is the warning, which is
// deliberately not a dialog: an editor raising a modal window is a host hazard this product has
// never taken, and the Save dialog already establishes the house answer -- a warn-coloured state
// in the control the user was working in. The preset that is loaded keeps its name, its tick and
// its sound, and the file that was refused is still on disk and still in the menu.
void AnamorphAudioProcessorEditor::presetLoadFinished (bool ok)
{
    // Success CLEARS the warning rather than merely not raising one: the two states describe the
    // same slot, so a preset that loads while a previous refusal is still on screen must take the
    // slot back at once. Without the clear the user saw `PRESET UNREADABLE` for the remainder of
    // the 1.5 s over a preset that had loaded, with its name suppressed the whole time.
    if (ok) { knobSweepTime  = 0.45;   // sweep the knobs to the preset (#3)
              presetWarnTime = 0.0; }
    else      presetWarnTime = 1.5;    // seconds; decremented on the frame clock
    refreshPresetDisplay();
}

// Prev/next. `step` itself skips rows that will not load (ADR-0055), so a `failed` here means the
// whole list refused, not merely the neighbour -- which is the only case the warning should fire
// for, since a skipped row is not a failure the user needs to be told about.
void AnamorphAudioProcessorEditor::stepPreset (int delta)
{
    processor.getPresets().step (delta,
        [safeThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)] (bool ok)
        { if (safeThis != nullptr) safeThis->presetLoadFinished (ok); });
}

void AnamorphAudioProcessorEditor::showPresetMenu()
{
    // ADOPT FIRST, like every other message-thread entry point that reads program state
    // (D-2 round 16, ADR-0036 §23). This one did not, and it is the only preset-family
    // entry point that did not: the tick below is drawn from `currentIndex()`, so with a
    // host restore already pending the menu opened with the check mark on the OUTGOING
    // session's row and kept it for the life of the popup -- the menu is built once and
    // the 20 Hz adopt cannot rebuild it. Display only (the row the user clicks is an
    // ABSOLUTE index into `list`, which no adoption reorders), but wrong on screen, and
    // one call removes the exception rather than documenting it.
    // ROUND 28 (Devin R802-807): the NON-BLOCKING arm, and the reason is that this line is
    // reachable from a pumped click exactly as Undo is. The blocking arm waits for
    // `soundReplacement`, which a host thread can be holding while it waits for a parameter's
    // `listenerLock` this thread holds -- the cycle the state commands now refuse to supply. A
    // menu cannot be deferred (it is opened synchronously and modally), so it takes the other
    // answer: a refused drain leaves the tick on the outgoing row for the life of THIS popup and
    // the 20 Hz adopt repairs it before the next one. Display only, bounded to one opening, and
    // strictly better than the wait.
    const juce::Component::SafePointer<AnamorphAudioProcessorEditor> menuAlive (this);
    processor.adoptPendingHostState (/*mayBlock*/ false);
    if (menuAlive == nullptr) return; // NR-025: latency notification can destroy this editor

    auto& pm = processor.getPresets();
    pm.refresh();

    juce::PopupMenu m;
    // With no parent, JUCE's MenuWindow is an independent always-on-top DESKTOP window
    // owned by the process-global ModalComponentManager -- the editor holds no reference
    // to it and is never consulted, so it survived the plug-in window being torn down.
    // Worse, JUCE's own self-heal cannot fire: MenuWindow::windowIsStillValid() dismisses
    // when `componentAttachedTo != options.getTargetComponent()`, but BOTH are
    // WeakReference<Component> to `presetName`, so on the editor's death they null in the
    // same instant and the comparison is false. That left the menu on screen, and clicking
    // an item ran the callback below on a destroyed editor -- the crash.
    //
    // `.withParentComponent (this)` makes the ctor take `pc->addChildComponent (this)`
    // instead of `addToDesktop`, so the menu is a CHILD: it is clipped to the editor,
    // stacks with it (it goes behind with our window instead of floating over the next
    // plug-in), and ModalComponentManager's ComponentMovementWatcher cancels it with
    // result 0 on the editor's destruction or hide.
    //
    // Dropping setLookAndFeel (&lnf) is part of the same move, not a separate fix. The
    // MenuWindow COPIES the menu's look-and-feel into its own Component::lookAndFeel
    // slot (juce_PopupMenu.cpp:400) -- that slot is a WeakReference (juce_Component.h),
    // so it NULLED rather than dangled when the editor died, and a null slot falls back
    // to the default LookAndFeel_V4: exactly the "hovering loses the custom styling"
    // symptom. (The `PopupMenu m` below is a stack local and is long gone by then; the
    // reference that outlives us is the window's copy.) Parented,
    // Component::getLookAndFeel() walks up to the editor's own `lnf` instead, and every
    // ItemComponent is built after the parenting, so the family styling arrives with
    // nothing stored anywhere to go stale.
    //
    // Do NOT "restore" setLookAndFeel here as a measurement fix -- measurement already
    // uses ours. The MenuWindow ctor parents at juce_PopupMenu.cpp:404-406 and only
    // then builds the items (:487), and ItemComponent calls parent.addAndMakeVisible
    // BEFORE getIdealSize (:146-153), which resolves through getLookAndFeel(). Setting
    // it back would instead re-arm the ~LookAndFeel assertion (it fires on any live
    // WeakReference), because `lnf` is a member and so is destroyed BEFORE this
    // editor's Component base -- i.e. before the menu is asynchronously cancelled, so
    // it would fire on every window-closed-with-the-menu-open in a debug build.
    //
    // THREE calls still use the DEFAULT look-and-feel reference captured before
    // parenting. These run later. setOpaque (:482) is inert: colours::bgPanel
    // is opaque. preparePopupMenuWindow (:530) is NOT inert any more: since 0.9.3
    // AnamorphLookAndFeel overrides it as the pop-up-tracking hook, and the DEFAULT
    // look-and-feel's implementation is the empty LookAndFeel_V2 one -- so our override
    // simply never runs for THIS menu. That is not a loose end, it is the reason
    // `presetMenusOpen` exists; the block at the showMenuAsync call below spells out
    // why parenting cannot change it. The third call is
    // LOAD-BEARING: getParentComponentForMenuOptions (:386, in the member-init list),
    // whose return value is what actually installs the parent below. Every JUCE
    // look-and-feel inherits LookAndFeel_V2's implementation, which returns
    // options.getParentComponent() unchanged -- but the process-global default is not
    // ours, so a host or another plug-in that installs one overriding it to return
    // nullptr would silently discard the parenting and drop this menu back to a desktop
    // window. Only the SafePointer below would still hold. Not reachable through
    // anything Anamorph owns; recorded so it is not rediscovered as a mystery.
    //
    // maxColumns 1 preserves TODAY's shape: a parented menu is budgeted against the
    // editor (~688 px in Simple mode) rather than the display, and JUCE reacts to
    // overflow by adding COLUMNS before it scrolls -- past ~14 user presets the list
    // would silently become two columns. Same option the combo popups already use.
    // The alternatives to parenting were both worse: dismissAllActiveMenus() in the
    // destructor walks a process-global list and would also close ANOTHER instance's
    // (or another JUCE plug-in's) open menu, and a shared static LookAndFeel trades
    // this for static-destruction order at DLL unload.
    // Bind the async result to this menu. A rescan can move the selected file
    // or remove it before the callback runs. Command IDs follow the last row.
    auto rows = pm.entries();
    const int saveId = rows.size() + 1, loadId = rows.size() + 2;
    const int cur = pm.currentIndex();
    m.addSectionHeader ("FACTORY");
    bool userHeader = false;
    for (int i = 0; i < rows.size(); ++i)
    {
        const auto& e = rows.getReference (i);
        if (! e.isFactory && ! userHeader) { m.addSectionHeader ("USER"); userHeader = true; }
        m.addItem (i + 1, e.name, true, i == cur);
    }
    const juce::String ellip = juce::String::charToString ((juce::juce_wchar) 0x2026);
    m.addSeparator();
    m.addItem (saveId, "Save Preset" + ellip);
    m.addItem (loadId, "Load Preset" + ellip); // OS file chooser (#3)

    // Widen the list so the longest factory name ("Synth Dimension") shows in
    // full -- the slot itself is narrow (#8).
    // This menu does NOT reach AnamorphLookAndFeel::onPopupMenuWindowCreated, so it is tracked here
    // instead. Re-verified against the pinned tree, because "the menu is parented to the editor, so
    // it must inherit our look-and-feel" is the natural guess and it is wrong: MenuWindow binds
    // `auto& lf = getLookAndFeel()` at juce_PopupMenu.cpp:402, BEFORE pc->addChildComponent (this)
    // at :406, and preparePopupMenuWindow is called through that same bound REFERENCE at :530 (its
    // only call site in the file). Parenting afterwards cannot rebind a reference. With this menu's
    // own look-and-feel null -- findLookAndFeel returns menu.lookAndFeel.get() at :1490-1494 -- what
    // :402 resolves is the process DEFAULT look-and-feel, so our override never runs for it.
    //
    // Raising the shield BEFORE showMenuAsync also settles the z-order: the menu is parented to this
    // editor, and JUCE appends a new child in front of the existing ones, so a shield raised first
    // stays behind the menu and in front of everything else.
    ++presetMenusOpen;
    refreshPopupShield();
    m.showMenuAsync (juce::PopupMenu::Options()
                         .withTargetComponent (presetName)
                         .withParentComponent (this)     // lifetime + look-and-feel; see above
                         .withMaximumNumColumns (1)      // stay one column; see above
                         .withMinimumWidth (228),
        // SafePointer, not a raw `this` -- and NOT redundant next to the parenting above:
        // the watcher's cancel() is ASYNCHRONOUS, so between the editor's ~Component and
        // the async dismissal the menu is parentless but its 20 Hz MouseSourceState timer
        // is still running and can still emit a NON-zero result. This closes that window.
        [safeThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this),
         menuRows = std::move (rows), saveId, loadId] (int r)
        {
            // Lower the shield first, on EVERY outcome including a cancel (r == 0) -- this runs
            // from the modal callback, after the dismissing click has already been swallowed.
            if (safeThis != nullptr)
            {
                safeThis->presetMenusOpen = juce::jmax (0, safeThis->presetMenusOpen - 1);
                safeThis->refreshPopupShield();
            }
            if (r == 0 || safeThis == nullptr) return;
            if (r == saveId) { safeThis->showSavePreset (true); return; }
            if (r == loadId) { safeThis->showLoadPreset(); return; }
            // The load path masks the level jump itself, and only if it loads (ER-GUI-06).
            // 0.9.9 (ADR-0055): an ABSOLUTE pick reports and STAYS -- the user named this row, so a
            // row that will not load must not silently move the selection somewhere else. The
            // sweep and the refresh moved into the completion for the same reason they did on the
            // chooser path in round 27: they are the success UI.
            safeThis->processor.getPresets().loadEntry (menuRows[r - 1],
                [inner = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (safeThis)] (bool ok)
                { if (inner != nullptr) inner->presetLoadFinished (ok); });
        });
}

void AnamorphAudioProcessorEditor::showLoadPreset()
{
    auto dir = anamorph::PresetManager::presetDirectory();
    dir.createDirectory(); // so the chooser opens somewhere sensible even when empty
    fileChooser = std::make_unique<juce::FileChooser> (
        "Load Anamorph Preset", dir, "*" + anamorph::PresetManager::fileSuffix());

    fileChooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles,
        // Same hazard as the preset menu above, one step further along the same path
        // ("Load Preset..." opens this chooser): the OS chooser is modal to the HOST,
        // not to us, so closing the plug-in window while it is open would run this
        // callback on a destroyed editor.
        [safeThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this)]
        (const juce::FileChooser& fc)
        {
            if (safeThis == nullptr) return;
            const auto file = fc.getResult();
            if (file.existsAsFile())
            {
                // The chooser reaches any file on the machine, so this is the path most likely to
                // be handed a foreign preset -- and the one where a duck for a refused load was
                // most visible. The masking now comes from the load path itself (ER-GUI-06).
                // ROUND 27 (R640): the sweep and the refresh are the SUCCESS UI, so they run
                // when the load has actually happened -- which for a load deferred behind an open
                // user transaction is later, and for a foreign or unparsable file is never. The
                // parse is synchronous either way, so "not an Anamorph preset" is still answered
                // the instant the chooser closes.
                // 0.9.9 (ADR-0055): the failure arm is no longer a silent `return`. The user
                // pointed at a file and it was refused -- for a foreign root as before, and now
                // also for a second document appended to the first, for trailing junk, for a
                // malformed structure, or for bytes we will not hand to the parser at all.
                safeThis->processor.getPresets().loadFile (file,
                    [inner = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (safeThis)]
                    (bool ok)
                    { if (inner != nullptr) inner->presetLoadFinished (ok); });
            }
        });
}

bool AnamorphAudioProcessorEditor::SaveNameEditor::keyPressed (const juce::KeyPress& key)
{
    if (key.isKeyCode (juce::KeyPress::returnKey))
    {
       #if JUCE_LINUX || JUCE_MAC || JUCE_WINDOWS
        if (! hasKeyboardFocus (false) || ! isFreshSaveReturn (key))
            return true;
       #else
        if (waitingForReturnRelease)
            return true;
       #endif
    }
    return juce::TextEditor::keyPressed (key);
}

#if ! JUCE_LINUX && ! JUCE_MAC && ! JUCE_WINDOWS
void AnamorphAudioProcessorEditor::SaveNameEditor::beginConfirmation()
{
    waitingForReturnRelease = juce::KeyPress::isKeyCurrentlyDown (juce::KeyPress::returnKey);
}

void AnamorphAudioProcessorEditor::SaveNameEditor::endConfirmation()
{
    waitingForReturnRelease = false;
}

bool AnamorphAudioProcessorEditor::SaveNameEditor::keyStateChanged (bool isKeyDown)
{
    if (waitingForReturnRelease && ! isKeyDown && ! juce::KeyPress::isKeyCurrentlyDown (juce::KeyPress::returnKey))
        endConfirmation();

    return juce::TextEditor::keyStateChanged (isKeyDown);
}

void AnamorphAudioProcessorEditor::SaveNameEditor::focusGained (FocusChangeType cause)
{
    if (waitingForReturnRelease && ! juce::KeyPress::isKeyCurrentlyDown (juce::KeyPress::returnKey))
        endConfirmation();

    juce::TextEditor::focusGained (cause);
}
#endif

void AnamorphAudioProcessorEditor::showSaveControls (bool show)
{
    saveTitle.setVisible (show);
    saveNameEditor.setVisible (show);
    saveOkButton.setVisible (show);
    saveCancelButton.setVisible (show);
    saveError.setVisible (false);
}

std::unique_ptr<AnamorphAudioProcessorEditor::Replacement> AnamorphAudioProcessorEditor::detachReplacement()
{
    auto old = std::move (replacement);
    if (old)
    {
        // The animation list is non-owning. Remove both entries before
        // focus or Save callbacks can run, including during a re-open.
        animated.removeIf ([&] (const AnimatedWidget& w) {
            return w.comp == &old->replace || w.comp == &old->cancel;
        });
        savePresetBackdrop.removeChildComponent (old.get());
    }
    return old;
}

void AnamorphAudioProcessorEditor::finishReplacement (Replacement& source, bool replace)
{
    if (replacement.get() != &source || ! savePresetBackdrop.isVisible()) return;

    // Detach before any user callbacks. Keep the dispatching component
    // alive until its current action returns, even for inline teardown.
    auto old = detachReplacement();
    showSaveControls (true);
    resized();

    const auto sameName = saveNameEditor.getText() == old->entered;
    if (replace && sameName)
    {
        submitSave (std::move (old->plan));
        return;
    }

    saveNameEditor.setSelectAllWhenFocused (false);
    focusSaveNameField (4);
    if (sameName) saveNameEditor.setHighlightedRegion (old->selection);
    saveNameEditor.setSelectAllWhenFocused (true);
}

void AnamorphAudioProcessorEditor::submitSave (anamorph::PresetManager::SavePlan plan)
{
    using Result = anamorph::PresetManager::SaveResult;
    const auto attempt = ++nextSaveAttempt;
    saveAttempt = attempt;
    setSavePending (true);
    processor.getPresets().saveUser (std::move (plan),
        [safeThis = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this), attempt] (Result result)
        {
            const bool ok = result == Result::saved;
            if (safeThis == nullptr) return;   // the editor went away while the save waited

            // THE INTERNAL HALF, unconditional: the write happened (or did not) regardless of
            // what the user has since done to the dialog, and the preset display describes the
            // session rather than the attempt.
            if (ok) safeThis->refreshPresetDisplay();

            // THE DIALOG HALF, only for the attempt that is still on screen. A completion from
            // a cancelled attempt must not close a newer dialog, clear its pending state,
            // overwrite its title or take its focus.
            if (safeThis == nullptr || safeThis->saveAttempt != attempt)
                return;

            safeThis->setSavePending (false);
            if (ok)
            {
                safeThis->showSavePreset (false);
            }
            else
            {
                // The dialog STAYS OPEN with the text intact, which is the same visible
                // outcome the synchronous failure always had -- the save failed visibly, and
                // the name is still there to correct or retry.
                safeThis->saveNameEditor.setColour (juce::TextEditor::outlineColourId,
                                                    colours::warn);
                safeThis->saveTitle.setText ("SAVE FAILED", juce::dontSendNotification);
                if (result == Result::changed || result == Result::unavailable)
                {
                    const auto* reason = result == Result::changed ? "Preset changed. Check the name and try again."
                                                                  : "Can't check this preset. Try a different name.";
                    safeThis->saveError.setText (reason, juce::dontSendNotification);
                    safeThis->saveError.setVisible (true);
                    safeThis->saveNameEditor.setDescription (reason);
                    safeThis->resized();
                }
                safeThis->focusSaveNameField (4);
            }
        });
}

void AnamorphAudioProcessorEditor::showSavePreset (bool show)
{
    // ROUND 28b (R405-406): EVERY show and EVERY hide ends the UI association with whatever save
    // was in flight. Cancel, Escape, the backdrop dismiss and the successful close all arrive
    // here, so this one line covers them without any of them having to remember to. The queued
    // write is NOT cancelled -- that is the owner's ruling, and the completion still runs; it
    // simply no longer owns the dialog.
    saveAttempt = 0;
    detachReplacement();
    showSaveControls (true);
   #if defined (JUCE_ANAMORPH_ORDERED_WINDOWS_CONFIRMATION)
    saveNameEditor.setWindowsConfirmationActive (show);
   #elif ! JUCE_LINUX && ! JUCE_MAC && ! JUCE_WINDOWS
    if (show)
        saveNameEditor.beginConfirmation();
    else
        saveNameEditor.endConfirmation();
   #endif
    savePresetBackdrop.setVisible (show);
    if (show)
    {
        savePresetBackdrop.toFront (false);
        resized();
        // The RAW name on purpose, not refreshPresetDisplay's placeholder: for a state that
        // carries no preset the right pre-fill is an empty field the user types into, never
        // "No Preset" offered as a preset file name.
        setSavePending (false);   // round 27 (R640): a fresh dialog, never the last one's state
        saveNameEditor.setText (processor.getPresets().currentName(), false);
        focusSaveNameField (4);
    }
}

// Focus the save-name field so typing (Space included) goes into the text and not
// to the host. A plain grabKeyboardFocus() from the preset-menu callback silently
// did NOTHING, and the retry below is what made it stick.
//
// The reason is NOT the ordering the pre-0.9.2 comment here gave. It claimed the
// menu's teardown + focus restoration run AFTER the user callback; against the pinned
// JUCE they run BEFORE it. ModalComponentManager::handleAsyncUpdate walks a modal
// item's callbacks in REVERSE attach order, and the user lambda is attached first
// (enterModalState, juce_PopupMenu.cpp:2381) with PopupMenuCompletionCallback second
// (:2382) -- so the completion callback runs first, destroying the menu window and
// calling toFront(true)/grabKeyboardFocus on the way out, and only then do we get
// called. What defeats the immediate grab is that OS focus transfer being
// asynchronous, not the menu still owning focus. (Since 0.9.2 the menu is PARENTED to
// this editor and has no peer of its own at all -- see showPresetMenu.)
//
// The retry stays regardless, because the abort it works around is not menu-specific:
// juce::Component::takeKeyboardFocus
// gives up on the whole internal focus move while the plug-in's own peer is not OS
// focused ("if (! peer->isFocused() || ...) return", juce_Component.cpp), and
// whether it is focused at that instant is the HOST's call. With no JUCE component
// focused, every keystroke stays with the host, which reads Space as transport --
// the failure KI-009 tracks in REAPER.
//
// So: try now (covers the standalone / already-focused case), then re-try on later
// message-loop passes until the grab actually STICKS. Bounded at 4 x 50 ms, and it
// stops the moment the field reports focus, so it cannot still be running while the
// user types.
// ADR-0036 ROUND 27 (Devin R640). The dialog's pending state, and the two things it has to do:
// stop a second click starting a second save while the first is still queued, and say that
// something is happening. It is deliberately not a modal spinner -- the wait is bounded by the
// user's own next action (the transaction they are in the middle of has to finish), so the honest
// signal is a disabled button and a label that reads as in-progress.
void AnamorphAudioProcessorEditor::setSavePending (bool pending)
{
    saveNameEditor.setDescription ({});
    if (saveError.isVisible())
    {
        saveError.setVisible (false);
        resized();
    }
    saveOkButton.setEnabled (! pending);
    saveTitle.setText (pending ? "SAVING..." : "SAVE PRESET", juce::dontSendNotification);
    if (! pending)
        saveNameEditor.setColour (juce::TextEditor::outlineColourId, colours::outline);
}

void AnamorphAudioProcessorEditor::focusSaveNameField (int attemptsLeft)
{
    if (! savePresetBackdrop.isVisible() || replacement) return; // the field no longer owns focus
    saveNameEditor.grabKeyboardFocus();
    if (attemptsLeft > 0 && ! saveNameEditor.hasKeyboardFocus (true))
        juce::Timer::callAfterDelay (50,
            [safe = juce::Component::SafePointer<AnamorphAudioProcessorEditor> (this), attemptsLeft]
            { if (safe != nullptr) safe->focusSaveNameField (attemptsLeft - 1); });
}

// ----------------------------------------------------------------------------
void AnamorphAudioProcessorEditor::paint (juce::Graphics& g)
{
    g.fillAll (colours::bg);

    auto top = getLocalBounds().removeFromTop (46).toFloat();
    g.setColour (colours::bgPanel);
    g.fillRect (top);
    g.setColour (colours::outline);
    g.drawLine (0, top.getBottom(), (float) getWidth(), top.getBottom(), 1.0f);

    g.setColour (colours::text);
    g.setFont (juce::Font (juce::FontOptions (22.0f)).withExtraKerningFactor (0.18f));
    g.drawText ("ANAMORPH", 18, 0, 240, 46, juce::Justification::centredLeft);
    g.setColour (colours::accent);
    g.setFont (juce::Font (juce::FontOptions (10.0f)).withExtraKerningFactor (0.25f));
    g.drawText ("STEREO TOOLS", 168, 0, 140, 46, juce::Justification::centredLeft);

    // Right control panel (WIDEN) -- spans the scope row only.
    const int rowH = advanced ? kScopeRowH : (kHeight - 46);
    auto right = juce::Rectangle<int> (getWidth() - 300, 46, 300, rowH).toFloat().reduced (8.0f);
    g.setColour (colours::bgPanel.withAlpha (0.55f));
    g.fillRoundedRectangle (right, 10.0f);

    if (advanced)
    {
        // Full-width MULTIBAND bar, then a full-width INPUT|OUTPUT block with a
        // central vertical divider in the Widen/Output style (0.6.8 #7).
        const int multiTop = 46 + kScopeRowH;
        const int ioTop     = multiTop + kMultiBarH;
        auto multiPanel = juce::Rectangle<int> (0, multiTop, getWidth(), kMultiBarH).toFloat().reduced (16.0f, 6.0f);
        auto ioPanel    = juce::Rectangle<int> (0, ioTop,     getWidth(), kIoH).toFloat().reduced (8.0f, 6.0f);
        g.setColour (colours::bgPanel.withAlpha (0.5f));
        g.fillRoundedRectangle (multiPanel, 10.0f);
        g.fillRoundedRectangle (ioPanel, 10.0f);

        g.setColour (colours::outline.withAlpha (0.6f));
        const float cx = ioPanel.getCentreX();
        g.drawLine (cx, ioPanel.getY() + 12.0f, cx, ioPanel.getBottom() - 12.0f, 1.0f);
    }
}

// ----------------------------------------------------------------------------
// The scope/meter block, separated out so the meter-reveal animation can re-run
// just this part per frame instead of the whole resized() (#6).
void AnamorphAudioProcessorEditor::layoutScopeArea()
{
    // The scope/meter block fills the scope+Widen row; INPUT/OUTPUT and the
    // Multiband bar are full-width tiers BELOW it (0.6.8 #7).
    auto leftArea = juce::Rectangle<int> (0, 46, getWidth() - 300, (advanced ? kScopeRowH : kHeight - 46));

    auto sa = leftArea.reduced (16);
    // 154, not 156: at 156 the meters-open scope was WIDTH-limited at 406 px
    // while the height cap is 408 px, so toggling Meters shaved 2 px off the
    // scope's (and the correlation meter's) top/bottom edges (#1).
    const int meterFull = 154; // fits 8 numbers + dB ruler; bars stay thin (#11/#17)
    const int reserve = juce::roundToInt (meterFull * meterAnim);
    const bool showMeter = reserve > 2;
    // Visibility is decided HERE, every animation frame: the moment the reserve
    // collapses past a couple of px the meter is hidden, so it can never be left
    // as a 1-2 px sliver on the left (the stuck strip, #2).
    if (levelMeter->isVisible() != showMeter)
        levelMeter->setVisible (showMeter);
    if (showMeter)
    {
        levelMeter->setBounds (sa.removeFromLeft (reserve));
        sa.removeFromLeft (juce::roundToInt (12.0f * meterAnim));
    }

    // Phase meter (right) + balance meter (bottom) hug the scope with an EQUAL gap,
    // and the whole scope+meter cluster is centred in the area -- so the
    // scope-to-phase and scope-to-balance gaps always match (0.6.7 #3).
    const int gap = 8, barW = 26;
    const int side = juce::jmin (sa.getWidth() - barW - gap, sa.getHeight() - barW - gap);
    auto cluster = sa.withSizeKeepingCentre (side + gap + barW, side + gap + barW);
    auto sq = juce::Rectangle<int> (cluster.getX(), cluster.getY(), side, side);
    scope->setBounds (sq);
    corrMeter->setBounds (sq.getRight() + gap, sq.getY(), barW, side);
    balanceMeter->setBounds (sq.getX(), sq.getBottom() + gap, side, barW);
}

void AnamorphAudioProcessorEditor::resized()
{
    applyWidenFonts(); // keep the Widen font sizes in lockstep with the (mode-dependent) layout (#F)
    dimOverlay.setBounds (getLocalBounds().withTrimmedTop (46));
    aboutBackdrop.setBounds (getLocalBounds());
    settingsBackdrop.setBounds (getLocalBounds());
    popupShield.setBounds (getLocalBounds());

    // About panel + clickable link
    aboutBackdrop.panel = getLocalBounds().withSizeKeepingCentre (440, 290);
    {
        auto pnl = aboutBackdrop.panel.reduced (30, 26);
        aboutLink.setBounds (pnl.getX(), aboutBackdrop.panel.getBottom() - 50, 170, 20);
    }

    // Settings panel
    {
        auto s = getLocalBounds().withSizeKeepingCentre (360, 318);
        settingsBackdrop.panel = s;
        auto inner = s.reduced (24, 20);
        settingsTitle.setBounds (inner.removeFromTop (20));
        inner.removeFromTop (12);
        oversampleLabel.setBounds (inner.removeFromTop (16));
        inner.removeFromTop (4); // a little more air below the label (#7)
        oversampleBox.setBounds (inner.removeFromTop (25).reduced (0, 1));
        inner.removeFromTop (12);
        uiScaleLabel.setBounds (inner.removeFromTop (16)); // window scale (F4)
        inner.removeFromTop (4);
        uiScaleBox.setBounds (inner.removeFromTop (25).reduced (0, 1));
        inner.removeFromTop (12);
        persistLabel.setBounds (inner.removeFromTop (16));
        inner.removeFromTop (4);
        // Extend 8 px left so the 8 px track inset lands the bar's left edge on the
        // same line as the labels / Oversampling combo above (#4).
        { auto pb = inner.removeFromTop (24); scopePersistK.setBounds (pb.withLeft (pb.getX() - 8)); }
        inner.removeFromTop (12);
        // Nudge the toggles right so their pills line up with the labels above (#5).
        tooltipsToggle.setBounds (inner.removeFromTop (26).withTrimmedLeft (4));
        inner.removeFromTop (6);
        animToggle.setBounds (inner.removeFromTop (26).withTrimmedLeft (4)); // (F3)
    }

    // Save-preset overlay (F2)
    {
        savePresetBackdrop.setBounds (getLocalBounds());
        if (replacement)
        {
            // Keep the short question's top edge aligned with Save. The new
            // row starts 60 units below centre, beyond even a retry's Save
            // (+54). More name lines grow the panel in both directions.
            auto panel = getLocalBounds().withSizeKeepingCentre (savePanelWidth, replacement->getHeight());
            savePresetBackdrop.panel = panel.translated (0, 15);
            replacement->setBounds (savePresetBackdrop.panel);
        }
        else
        {
            auto sp = getLocalBounds().withSizeKeepingCentre (savePanelWidth, saveError.isVisible() ? 172 : 148);
            savePresetBackdrop.panel = sp;
            auto in = sp.reduced (savePanelMargin, 18);
            saveTitle.setBounds (in.removeFromTop (20));
            if (saveError.isVisible()) saveError.setBounds (in.removeFromTop (24));
            in.removeFromTop (10);
            saveNameEditor.setBounds (in.removeFromTop (saveFieldHeight));
            in.removeFromTop (14);
            layoutSaveActions (in.removeFromTop (26), saveOkButton, saveCancelButton);
        }
    }

    auto r = getLocalBounds();

    // Reserve the two full-width bottom tiers (advanced): the INPUT|OUTPUT block at
    // the very bottom, the MULTIBAND bar above it (0.6.8 #7).
    juce::Rectangle<int> ioBlock, multiBar;
    if (advanced)
    {
        ioBlock  = r.removeFromBottom (kIoH);
        multiBar = r.removeFromBottom (kMultiBarH);
    }

    // ---- Top bar ----
    auto top = r.removeFromTop (46);
    {
        auto bar = top.reduced (8, 9);
        titleButton.setBounds (juce::Rectangle<int> (10, 0, 300, 46));
        bypassToggle.setBounds   (bar.removeFromRight (84));
        advancedToggle.setBounds (bar.removeFromRight (66)); // wider so "Adv" fits (#7)
        bar.removeFromRight (6);
        settingsButton.setBounds (bar.removeFromRight (74));
        bar.removeFromRight (8);
        metersToggle.setBounds   (bar.removeFromRight (34)); // compact icon (#7)
        bar.removeFromRight (12);
        redoButton.setBounds (bar.removeFromRight (30));
        undoButton.setBounds (bar.removeFromRight (30));
        bar.removeFromRight (12);
        copyButton.setBounds (bar.removeFromRight (46));
        abControl.setBounds (bar.removeFromRight (46).reduced (0, 1)); // shorter oval (#4)

        // Preset browser between the title and the A/B group (F2): ‹ name ›.
        auto pr = juce::Rectangle<int> (318, 9, bar.getRight() - 12 - 318, 28);
        presetPrev.setBounds (pr.removeFromLeft (22));
        presetNext.setBounds (pr.removeFromRight (22));
        presetName.setBounds (pr.reduced (2, 0));
    }

    auto content = r;
    auto rightPanel = content.removeFromRight (300);

    // ---- Scope + meters (with the reveal animation) ----
    layoutScopeArea();

    auto placeKnob = [] (juce::Rectangle<int> area, juce::Slider& s, juce::Label& l)
    { l.setBounds (area.removeFromBottom (15)); s.setBounds (area.reduced (3, 1)); };

    // ---- Right column: WIDEN (both modes) ----
    {
        auto twoKnob = [&] (juce::Rectangle<int> row, juce::Slider& s1, juce::Label& l1,
                            juce::Slider& s2, juce::Label& l2)
        { placeKnob (row.removeFromLeft (row.getWidth() / 2), s1, l1); placeKnob (row, s2, l2); };
        // Equal halves with the seam on the module's centre line -- see kAlgoRowGap / algoBoxWidth
        // at the top of this file for the geometry and for why they live at file scope.
        auto layoutAlgoRow = [&] (juce::Rectangle<int> algoRow)
        {
            const int w = algoBoxWidth (algoRow.getWidth());
            algorithmBox.setBounds (algoRow.removeFromLeft  (w).reduced (0, 1));
            haasSideBox .setBounds (algoRow.removeFromRight (w).reduced (0, 1));
            dimModeBox  .setBounds (haasSideBox.getBounds());
        };
        auto layoutCharacter = [&] (juce::Rectangle<int> cell, juce::Slider& wK, juce::Label& wL)
        {
            placeKnob (cell.removeFromLeft (cell.getWidth() / 2), wK, wL);
            placeKnob (cell, haasDelayK, haasDelayL);
            placeKnob (cell, velvetK, velvetL);
            placeKnob (cell.withTrimmedRight (cell.getWidth() / 2), chorusRateK, chorusRateL);
            placeKnob (cell.withTrimmedLeft  (cell.getWidth() / 2), chorusDepthK, chorusDepthL);
        };

        if (! advanced)
        {
            const int blockH = 16 + 8 + 30 + 26 + 148 + 18 + 148; // ~394
            auto col = rightPanel.reduced (22, 0);
            col.removeFromTop (juce::jmax (16, (col.getHeight() - blockH) / 2));

            { auto lr = col.removeFromTop (16); algoOptLabel.setBounds (lr.removeFromRight (algoBoxWidth (lr.getWidth()))); algorithmLabel.setBounds (lr); }
            col.removeFromTop (8);
            layoutAlgoRow (col.removeFromTop (30));
            col.removeFromTop (26);
            twoKnob (col.removeFromTop (148), driveK, driveL, amountK, amountL);
            col.removeFromTop (18);
            layoutCharacter (col.removeFromTop (148), widthK, widthL);
        }
        else
        {
            // ADVANCED: WIDEN alone now fills the right column; OUTPUT moved to the
            // bottom block. The four knobs sit a touch higher for a more balanced
            // column (0.6.9 #17).
            auto col = rightPanel.reduced (20, 14);
            { auto lr = col.removeFromTop (16); algoOptLabel.setBounds (lr.removeFromRight (algoBoxWidth (lr.getWidth()))); algorithmLabel.setBounds (lr); }
            col.removeFromTop (8);
            layoutAlgoRow (col.removeFromTop (30));
            col.removeFromTop (40);
            twoKnob (col.removeFromTop (140), driveK, driveL, amountK, amountL);
            col.removeFromTop (44);
            layoutCharacter (col.removeFromTop (140), widthK, widthL);
        }
    }

    // ---- MULTIBAND: full-width spectral band editor (slightly inset) ----
    if (advanced && ! multiBar.isEmpty())
    {
        auto m = multiBar.reduced (16, 6);
        auto head = m.removeFromTop (18).reduced (8, 0);
        multibandLabel.setBounds (head.removeFromLeft (head.getWidth() - 56));
        mbEnableToggle.setBounds (head.removeFromRight (52));
        m.removeFromTop (2);
        if (imager) imager->setBounds (m.reduced (2, 0));
    }

    // ---- INPUT | OUTPUT horizontal block (full width, vertical divider) ----
    if (advanced && ! ioBlock.isEmpty())
    {
        auto block = ioBlock.reduced (8, 6);
        const int half = block.getWidth() / 2;
        auto inputHalf  = block.removeFromLeft (half);
        auto outputHalf = block; // right half (divider drawn in paint)

        // INPUT (left): combos + five toggles, vertically centred so the lower half
        // no longer sits empty; Balance knob centred on the right (0.6.9 #19/#21).
        {
            auto a = inputHalf.reduced (14, 8);
            inputModuleLabel.setBounds (a.removeFromTop (15));
            a.removeFromTop (4);

            auto bal = a.removeFromRight (96);
            {
                auto blk = bal.withSizeKeepingCentre (bal.getWidth(), 112);
                balanceL.setBounds (blk.removeFromBottom (15));
                balanceK.setBounds (blk.reduced (12, 2));
            }
            a.removeFromRight (12);

            const int comboH  = 14 + 3 + 26;
            const int togH     = 50;
            const int gapCT    = 18;
            const int contentH = comboH + gapCT + togH;
            a.removeFromTop (juce::jmax (0, (a.getHeight() - contentH) / 2));

            auto combos = a.removeFromTop (comboH);
            {
                auto cm = combos.removeFromLeft (combos.getWidth() / 2 - 6);
                channelModeLabel.setBounds (cm.removeFromTop (14)); cm.removeFromTop (3);
                channelModeBox.setBounds (cm.removeFromTop (26));
                combos.removeFromLeft (12);
                soloLabel.setBounds (combos.removeFromTop (14)); combos.removeFromTop (3);
                soloBox.setBounds (combos.removeFromTop (26));
            }
            a.removeFromTop (gapCT);
            auto tog = a.removeFromTop (togH);
            const int tw = tog.getWidth() / 5;
            monoToggle.setBounds (tog.removeFromLeft (tw));
            swapToggle.setBounds (tog.removeFromLeft (tw));
            msToggle.setBounds   (tog.removeFromLeft (tw));
            polLToggle.setBounds (tog.removeFromLeft (tw));
            polRToggle.setBounds (tog);
        }

        // OUTPUT (right): Mix / Balance / Output knobs (sized like Input Balance, tight
        // and pushed left) + a Level-Match column wide enough to show the full label and
        // put Apply on the same line as the readout; Mono Maker is the bottom row, the
        // whole block centred with only a small knob-to-Mono gap (0.6.11 #8/#10/#11).
        {
            auto a = outputHalf.reduced (14, 8);
            outputModuleLabel.setBounds (a.removeFromTop (15));
            a.removeFromTop (2);

            const int knobH = 86, gap = 12, monoH = 22;
            a.removeFromTop (juce::jmax (0, (a.getHeight() - (knobH + gap + monoH)) / 2));

            auto knobRow = a.removeFromTop (knobH);
            // Centre [3 knobs | gap | Level-Match column] so the empty band between the
            // knobs and Level Match shrinks while the spacing stays balanced (#7).
            const int kw = 74, kg = 6, gapLM = 22, lmW = 134;
            const int clusterW = 3 * kw + 2 * kg + gapLM + lmW;
            knobRow.removeFromLeft (juce::jmax (0, (knobRow.getWidth() - clusterW) / 2));
            placeKnob (knobRow.removeFromLeft (kw), mixK, mixL);
            knobRow.removeFromLeft (kg);
            placeKnob (knobRow.removeFromLeft (kw), outBalanceK, outBalanceL);
            knobRow.removeFromLeft (kg);
            placeKnob (knobRow.removeFromLeft (kw), outputK, outputL);
            knobRow.removeFromLeft (gapLM);
            auto lmCol = knobRow.removeFromLeft (lmW);

            {
                auto c = lmCol;
                c.removeFromTop (juce::jmax (0, (c.getHeight() - 58) / 2));
                autoMatchToggle.setBounds (c.removeFromTop (22).reduced (0, 1)); // same height as Mono Maker
                c.removeFromTop (14); // a touch more air: Level Match up, Apply Gain + readout down (0.6.14 #7)
                auto ar = c.removeFromTop (22);
                applyGainButton.setBounds (ar.removeFromLeft (76).reduced (0, 1));
                ar.removeFromLeft (6);
                matchReadout.setBounds (ar);
            }

            a.removeFromTop (gap);
            auto mono = a.removeFromTop (monoH);
            monoMakerToggle.setBounds (mono.removeFromLeft (98).reduced (0, 1));
            mono.removeFromLeft (4);
            monoFreqK.setBounds (mono.reduced (0, 1));
        }
    }
}
