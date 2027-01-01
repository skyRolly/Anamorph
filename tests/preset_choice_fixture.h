#pragma once

// Existing native Return witnesses still require both posted stages.
// For a seeded destination the second stage opens the question. Exercise
// the actual JUCE accessibility action as a separate choice.
namespace presetChoice
{
struct Buttons
{
    juce::Component::SafePointer<juce::Button> replace, cancel;

    explicit Buttons (juce::TextEditor& field)
    {
        auto* panel = field.getParentComponent();
        if (panel == nullptr) return;
        for (auto* group : panel->getChildren())
        {
            if (! group->isVisible() || group->getTitle() != "Replace existing preset?") continue;
            for (auto* child : group->getChildren())
                if (auto* b = dynamic_cast<juce::Button*> (child))
                {
                    if (b->getButtonText() == "Replace") replace = b;
                    if (b->getButtonText() == "Cancel") cancel = b;
                }
        }
    }

    bool matches (const juce::String& name) const
    {
        return replace != nullptr && cancel != nullptr
            && replace->getParentComponent() == cancel->getParentComponent()
            && replace->getParentComponent()->getDescription() == name
            && replace->getRight() < cancel->getX()
            && replace->getY() == cancel->getY()
            && replace->getExplicitFocusOrder() < cancel->getExplicitFocusOrder();
    }
};

template <class Fixture>
void confirm (Fixture& test, juce::TextEditor& field, const juce::String& name)
{
    const Buttons question (field);
    test.require (question.matches (name) && question.cancel->hasKeyboardFocus (false)
                  && question.replace->isShowing() && ! field.isShowing(),
                  "full target with Replace left, Cancel right and safe initial focus");
    auto* handler = question.replace->getAccessibilityHandler();
    test.require (handler != nullptr && handler->getActions().invoke (juce::AccessibilityActionType::press),
                  "a separate accessible Replace activation was admitted");
}
}
