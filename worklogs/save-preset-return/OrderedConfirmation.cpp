#include <juce_gui_basics/juce_gui_basics.h>
#include <juce_gui_basics/native/juce_X11OrderedConfirmation_linux.h>

using State = juce::detail::X11OrderedConfirmationKey;
using Result = juce::KeyPress::X11Confirmation;

constexpr State afterRelease (bool queuedRepeatPair)
{
    State key { State::pressed, 0 };
    key.observeRelease (100, queuedRepeatPair);
    return key;
}

static_assert (afterRelease (false).physical == State::released);
static_assert (afterRelease (false).classifyPress (100) == Result::repeatOrOverlap,
               "a split repeat with no paired press queued must reject the same timestamp");
static_assert (afterRelease (false).classifyPress (101) == Result::fresh,
               "a distinct later press after the same release is fresh");
static_assert (afterRelease (true).classifyPress (101) == Result::repeatOrOverlap);
static_assert (State { State::pressed, 99 }.classifyPress (100) == Result::repeatOrOverlap);
static_assert (State { State::unknown, 99 }.classifyPress (100) == Result::indeterminate);
