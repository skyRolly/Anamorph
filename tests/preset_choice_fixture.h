#pragma once

// Existing native Return witnesses still require both posted stages.
// For a seeded destination the second stage opens the question. Exercise
// the focused action and the actual JUCE accessibility tree separately.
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
            if (! group->isVisible() || group->getTitle() != "Replace existing preset") continue;
            for (auto* child : group->getChildren())
                if (auto* b = dynamic_cast<juce::Button*> (child))
                {
                    if (b->getButtonText() == "Replace") replace = b;
                    if (b->getButtonText() == "Cancel") cancel = b;
                }
        }
    }

    bool exposesActions (const juce::String& name) const
    {
        if (! matches (name)) return false;
        auto* group = replace->getParentComponent()->getAccessibilityHandler();
        if (group == nullptr || group->getRole() != juce::AccessibilityRole::group
            || group->getTitle() != "Replace existing preset" || group->getDescription() != name)
            return false;

        const auto actions = group->getChildren();
        if (actions.size() != 2) return false;
        size_t index = 0;
        for (auto* choice : { replace.getComponent(), cancel.getComponent() })
        {
            auto* button = choice->getAccessibilityHandler();
            if (button == nullptr || button != actions[index++] || button->getRole() != juce::AccessibilityRole::button
                || button->getTitle() != choice->getButtonText()
                || button->getDescription() != choice->getButtonText() + ". " + group->getTitle() + ". " + name + ". This can't be undone."
                || ! button->getActions().contains (juce::AccessibilityActionType::press))
                return false;
        }
        return true;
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
    test.require (question.matches (name) && question.replace->hasKeyboardFocus (false)
                  && question.replace->isShowing() && ! field.isShowing(),
                  "full target with Replace left, Cancel right and initial focus on Replace");
    test.require (question.exposesActions (name), "named group exposes both distinct accessible actions in visual order");
    auto* handler = question.replace->getAccessibilityHandler();
    test.require (handler != nullptr && handler->getActions().invoke (juce::AccessibilityActionType::press),
                  "a separate accessible Replace activation was admitted");
}
}
