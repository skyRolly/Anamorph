// Included only by the disposable Windows trace build in the existing State fixture.
// All injection addresses the foreground HWND owned by this test thread.

struct FormerFocusTrace
{
    using Event = juce::detail::WindowsConfirmationTrace;
    struct Row
    {
        Event event {};
        MSG dispatch {};
        bool hasDispatch = false;
    };

    explicit FormerFocusTrace (Fixture& fixture) : test (fixture)
    {
        juce::detail::setWindowsConfirmationTraceForTesting ([] (void* raw, const Event& event) noexcept {
            auto& self = *static_cast<FormerFocusTrace*> (raw);
            if (self.count == self.rows.size()) { self.overflow = true; return; }
            auto& row = self.rows[self.count++];
            row.event = event;
            if (self.test.dispatchingMessage != nullptr)
            {
                row.dispatch = *self.test.dispatchingMessage;
                row.hasDispatch = true;
            }
            const auto flags = static_cast<unsigned> (event.flags);
            std::printf ("Win32 trace %zu stage=%s hwnd=%p peer=%u focus=%p juce=%p focused-peer=%u dialog=%llu "
                         "msg=0x%x key=0x%llx flags=0x%x scan=0x%x extended=%u time=%u xy=%ld,%ld "
                         "extra=0x%llx source=%d origin=%u device=%u original-msg=%d hook-wparam=0x%llx "
                         "order=%llu held=%u unknown=%u dispatch-scope=%d dispatch-time=%u\n",
                         self.count, event.point, event.targetWindow, static_cast<unsigned> (event.windowPeer),
                         event.nativeFocus, event.focusedComponent, static_cast<unsigned> (event.focusedPeer),
                         static_cast<unsigned long long> (event.dialogGeneration), event.message,
                         static_cast<unsigned long long> (event.key), flags, (flags >> 16) & 0xffu,
                         (flags >> 24) & 1u, static_cast<unsigned> (event.time), event.pointX, event.pointY,
                         static_cast<unsigned long long> (event.extraInfo), event.sourceAvailable, event.origin,
                         event.device, event.originalMessage, static_cast<unsigned long long> (event.hookFlags),
                         static_cast<unsigned long long> (event.order),
                         event.pending, event.possibleOpening, row.hasDispatch,
                         static_cast<unsigned> (row.dispatch.time));
        }, this);
    }

    ~FormerFocusTrace() { juce::detail::setWindowsConfirmationTraceForTesting (nullptr, nullptr); }

    template<class Match>
    const Row* find (size_t from, Match match) const
    {
        for (; from < count; ++from)
            if (match (rows[from])) return &rows[from];
        return nullptr;
    }

    const Event& last() const
    {
        test.require (count > 0 && ! overflow, "complete bounded native trace");
        return rows[count - 1].event;
    }

    Fixture& test;
    std::array<Row, 1024> rows {};
    size_t count = 0;
    bool overflow = false;
};

constexpr unsigned heldBit (unsigned identity) { return identity == mainReturn ? 1u : 2u; }

bool matchesReturn (UINT message, WPARAM key, LPARAM flags, unsigned identity, bool down)
{
    constexpr unsigned mask = (0x1ffu << 16) | (1u << 31);
    return message == (down ? WM_KEYDOWN : WM_KEYUP) && key == VK_RETURN
        && (static_cast<unsigned> (flags) & mask) == (static_cast<unsigned> (keyFlags (identity, down)) & mask);
}

bool sameEnvelope (const MSG& a, const MSG& b)
{
    return a.hwnd == b.hwnd && a.message == b.message && a.wParam == b.wParam && a.lParam == b.lParam
        && a.time == b.time && a.pt.x == b.pt.x && a.pt.y == b.pt.y;
}

bool sameEnvelope (const FormerFocusTrace::Event& event, const MSG& message)
{
    return event.originalMessage && event.targetWindow == message.hwnd && event.message == message.message
        && event.key == message.wParam && event.flags == message.lParam && event.time == message.time
        && event.pointX == message.pt.x && event.pointY == message.pt.y;
}

bool atPoint (const FormerFocusTrace::Event& event, const char* point)
{
    return std::strcmp (event.point, point) == 0;
}

bool ownsForeground (HWND window)
{
    DWORD process = 0;
    return window != nullptr && GetFocus() == window && GetForegroundWindow() == GetAncestor (window, GA_ROOT)
        && GetWindowThreadProcessId (window, &process) == GetCurrentThreadId() && process == GetCurrentProcessId();
}

struct TestInputStream
{
    explicit TestInputStream (Window& recoveryWindow) : recovery (recoveryWindow) {}

    ~TestInputStream()
    {
        if (held == 0) return;
        const auto window = recovery.hwnd();
        if (! ownsForeground (window))
        {
            if (window != nullptr) SetForegroundWindow (window);
            if (window != nullptr) SetFocus (window);
        }
        if (! ownsForeground (window))
        {
            std::fprintf (stderr, "Win32 cleanup could not reacquire the owned foreground HWND; held mask=%u\n", held);
            return;
        }
        for (const auto identity : { mainReturn, keypadEnter })
        {
            if ((held & heldBit (identity)) != 0)
            {
                const auto count = insert (identity, false, ++serial, 0);
                std::fprintf (stderr, "Win32 cleanup key-up queued to owned HWND=%p accepted=%u key=0x%x\n",
                              static_cast<void*> (window), count, identity);
            }
        }
    }

    ULONG_PTR send (Window& target, unsigned identity, bool down, DWORD stamp = 0)
    {
        target.test.require (ownsForeground (target.hwnd()), "SendInput target is this test thread's owned foreground HWND");
        const auto tag = ++serial;
        const auto inserted = insert (identity, down, tag, stamp);
        std::printf ("Win32 SendInput hwnd=%p thread=%lu focus=%p tag=0x%llx scan=0x1c extended=%d down=%d "
                     "requested-time=%lu accepted=%u\n", static_cast<void*> (target.hwnd()), GetCurrentThreadId(),
                     static_cast<void*> (GetFocus()), static_cast<unsigned long long> (tag), identity == keypadEnter,
                     down, stamp, inserted);
        target.test.require (inserted == 1, "SendInput accepted the complete key transition");
        const auto bit = heldBit (identity);
        held = down ? held | bit : held & ~bit;
        return tag;
    }

    static UINT insert (unsigned identity, bool down, ULONG_PTR tag, DWORD stamp)
    {
        INPUT input {};
        input.type = INPUT_KEYBOARD;
        input.ki.wScan = 0x1c;
        input.ki.dwFlags = KEYEVENTF_SCANCODE | (identity == keypadEnter ? KEYEVENTF_EXTENDEDKEY : 0u)
                          | (down ? 0u : KEYEVENTF_KEYUP);
        input.ki.time = stamp;
        input.ki.dwExtraInfo = tag;
        return SendInput (1, &input, static_cast<int> (sizeof input));
    }

    Window& recovery;
    ULONG_PTR serial = 0x26150000u;
    unsigned held = 0;
};

void transferFocusWithoutRetrieval (FormerFocusTrace& trace, Window& from, Window& to)
{
    const auto since = trace.count;
    trace.test.require (ownsForeground (from.hwnd()) && from.hwnd() != to.hwnd(), "focus starts on the owned source HWND");
    SetFocus (to.hwnd());
    trace.test.require (ownsForeground (to.hwnd()), "synchronous native focus transfer reached the second owned HWND");
    trace.test.require (trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "wndproc-enter") && row.event.targetWindow == from.hwnd()
            && row.event.message == WM_KILLFOCUS;
    }) != nullptr && trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "wndproc-enter") && row.event.targetWindow == to.hwnd()
            && row.event.message == WM_SETFOCUS;
    }) != nullptr, "both synchronous focus messages were witnessed before queue removal");
}

MSG inspectPendingRelease (FormerFocusTrace& trace, Window& owner, unsigned identity)
{
    MSG message {};
    const auto deadline = juce::Time::getMillisecondCounterHiRes() + 3000.0;
    for (;;)
    {
        trace.test.require (ownsForeground (owner.hwnd()), "old HWND retained focus while waiting without removal");
        if (PeekMessageW (&message, owner.hwnd(), WM_KEYUP, WM_KEYUP, PM_NOREMOVE)) break;
        trace.test.require (juce::Time::getMillisecondCounterHiRes() < deadline, "observed release in input queue before removal");
        MsgWaitForMultipleObjectsEx (0, nullptr, 10, QS_INPUT, MWMO_INPUTAVAILABLE);
    }
    trace.test.require (message.hwnd == owner.hwnd() && matchesReturn (message.message, message.wParam, message.lParam, identity, false),
                        "pending release matches the owned HWND and requested physical alias");
    std::printf ("Win32 PM_NOREMOVE hwnd=%p time=%lu flags=0x%x\n", static_cast<void*> (message.hwnd),
                 message.time, static_cast<unsigned> (message.lParam));
    return message;
}

const FormerFocusTrace::Row* awaitNativeTransition (FormerFocusTrace& trace, size_t since, HWND window,
                                                     unsigned identity, bool down)
{
    const auto delivered = [&] {
        return trace.find (since, [&] (const auto& row) {
            const auto& e = row.event;
            return e.targetWindow == window && matchesReturn (e.message, e.key, e.flags, identity, down)
                && (atPoint (e, "wndproc-exit") || atPoint (e, "hook-consumed"));
        });
    };
    trace.test.require (trace.test.pumpUntil ([&] { return delivered() != nullptr; }), "original key transition reached JUCE");
    return delivered();
}

void injectAndObserve (FormerFocusTrace& trace, TestInputStream& input, Window& target, unsigned identity, bool down)
{
    const auto since = trace.count;
    (void) input.send (target, identity, down);
    (void) awaitNativeTransition (trace, since, target.hwnd(), identity, down);
}

void focusEditorShell (FormerFocusTrace& trace, Window& window)
{
    trace.test.require (window.focus(), "test window reacquired native focus");
    window.frame->setWantsKeyboardFocus (true);
    window.frame->grabKeyboardFocus();
    trace.test.require (juce::Component::getCurrentlyFocusedComponent() == window.frame.get(),
                        "JUCE shell focus belongs to this peer before opening Save");
}

void finishOneSave (FormerFocusTrace& trace, TestInputStream& input, Window& window,
                    unsigned identity, const juce::String& name, const juce::MemoryBlock& seed)
{
    const auto path = window.file (name);
    const auto before = window.effects();
    window.field->setText (name.dropLastCharacters (1), false);
    window.field->moveCaretToEnd();
    window.queue (WM_CHAR, 'z', keyFlags (mainReturn, true, false, 0x2c));
    trace.test.nativeFence (window.hwnd());
    trace.test.require (window.field->getText() == name, "queued text reached the actual Save field before confirmation");
    injectAndObserve (trace, input, window, identity, true);
    injectAndObserve (trace, input, window, identity, false);
    window.awaitSave (path, before);
    trace.test.require (window.effects() == Window::oneSave (before) && window.bytes (path) != seed
                        && window.processor.getPresets().currentName() == name,
                        "one later Save wrote exact queued identity and one metadata update to the intended preset");
    auto* width = window.processor.getAPVTS().getParameter (pid::width);
    const auto expected = std::bit_cast<std::uint32_t> (width->getValue());
    window.width (0.125f);
    trace.test.require (window.processor.getPresets().loadFile (path) == anamorph::PresetManager::OpResult::completed
                       && std::bit_cast<std::uint32_t> (width->getValue()) == expected,
                       "later Save reopened with the exact edited Width");
}

void formerWindowRelease (FormerFocusTrace& trace, TestInputStream& input, Window& a, Window& b, unsigned identity)
{
    const juce::String name = identity == mainReturn ? "Windows former main z" : "Windows former keypad z";
    const auto file = a.file (name);
    a.width (0.25f);
    trace.test.require (a.processor.getPresets().saveUser (name) == anamorph::PresetManager::OpResult::completed,
                        "seeded the intended existing preset before the native focus schedule");
    const auto seed = a.bytes (file);
    a.width (0.75f);
    focusEditorShell (trace, a);
    injectAndObserve (trace, input, a, identity, true);
    a.openDialog (name);
    auto* target = dynamic_cast<juce::detail::AnamorphWindowsConfirmationTarget*> (a.field);
    trace.test.require (target != nullptr && (trace.last().pending & heldBit (identity)) != 0,
                        "native opening key established the exact physical hold");
    const auto generation = target->getWindowsConfirmationGeneration();
    const auto before = a.effects();
    const auto tag = input.send (a, identity, false);
    const auto queued = inspectPendingRelease (trace, a, identity);
    const auto since = trace.count;
    transferFocusWithoutRetrieval (trace, a, b);
    const auto releaseAtA = [&] {
        return trace.find (since, [&] (const auto& row) {
            const auto& e = row.event;
            return e.nativeFocus == b.hwnd()
                && ((atPoint (e, "hook-remove") && sameEnvelope (e, queued))
                    || (atPoint (e, "wndproc-enter") && row.hasDispatch && sameEnvelope (row.dispatch, queued)));
        });
    };
    const auto releaseAtB = [&] {
        return trace.find (since, [&] (const auto& row) {
            const auto& e = row.event;
            return e.targetWindow == b.hwnd() && e.extraInfo == tag
                && matchesReturn (e.message, e.key, e.flags, identity, false);
        });
    };
    (void) trace.test.pumpUntil ([&] { return releaseAtA() != nullptr || releaseAtB() != nullptr; });
    const auto* witnessed = releaseAtA();
    std::printf ("Win32 former-focus premise=%s key=0x%x tag=0x%llx tag-matches=%d source-available=%d source-injected=%d\n",
                 witnessed != nullptr ? "observed-former-hwnd" : releaseAtB() != nullptr
                     ? "observed-retargeted" : "original-envelope-not-observed",
                 identity == mainReturn ? 0x1c : 0xe01c, static_cast<unsigned long long> (tag),
                 witnessed != nullptr && witnessed->event.extraInfo == tag,
                 witnessed != nullptr && witnessed->event.sourceAvailable,
                 witnessed != nullptr && witnessed->event.sourceAvailable && witnessed->event.origin == IMO_INJECTED);
    trace.test.require (a.focus(), "previous HWND regained native focus without reopening its dialog");
    a.field->grabKeyboardFocus();
    trace.test.require (trace.test.pumpUntil ([&] { return a.field->hasKeyboardFocus (false); })
                        && target->getWindowsConfirmationGeneration() == generation,
                        "same dialog generation retained its Save field after focus transfer");
    const auto pending = trace.last().pending & heldBit (identity);
    if (witnessed != nullptr)
        trace.test.require (pending != 0, "baseline preserved the observed old hold after its former-window release");
    trace.test.saveFences();
    trace.test.require (a.effects() == before && a.bytes (file) == seed && a.field->isShowing(),
                        "the old release left both Save stages, seeded bytes and dialog untouched");
    if (pending != 0)
    {
        injectAndObserve (trace, input, a, identity, true);
        injectAndObserve (trace, input, a, identity, false);
        trace.test.saveFences();
        trace.test.require (a.effects() == before && a.bytes (file) == seed && a.field->isShowing(),
                            "first post-transfer press left both Save stages, bytes and dialog untouched");
        std::printf ("Win32 former-focus baseline=extra-press-release key=0x%x\n", identity == mainReturn ? 0x1c : 0xe01c);
    }
    finishOneSave (trace, input, a, identity, name, seed);
}

bool probeCompanion (FormerFocusTrace& trace, TestInputStream& input, Window& window, unsigned heldIdentity,
                     const juce::String& name, const juce::MemoryBlock& seed, const Window::Effects& before,
                     const char* schedule, bool preserved)
{
    const auto companion = heldIdentity == mainReturn ? keypadEnter : mainReturn;
    injectAndObserve (trace, input, window, companion, true);
    injectAndObserve (trace, input, window, companion, false);
    trace.test.saveFences();
    const auto path = window.file (name);
    const auto saved = window.effects() == Window::oneSave (before) && window.bytes (path) != seed
                       && ! window.field->isShowing() && window.processor.getPresets().currentName() == name;
    const auto unchanged = window.effects() == before && window.bytes (path) == seed && window.field->isShowing();
    trace.test.require (unchanged || (saved && ! preserved), "companion produced no effects or one observed baseline Save after lost custody");
    std::printf ("Win32 %s companion-while-newer-key-held=%s\n", schedule, saved ? "saved-in-baseline" : "rejected");
    injectAndObserve (trace, input, window, heldIdentity, false);
    if (! saved) finishOneSave (trace, input, window, heldIdentity, name, seed);
    return saved;
}

void deferredHookForward (FormerFocusTrace& trace, TestInputStream& input, Window& old, Window& other,
                          unsigned identity, bool samePeer, bool requestSameTime)
{
    focusEditorShell (trace, old);
    injectAndObserve (trace, input, old, identity, true);
    const auto tag = input.send (old, identity, false);
    const auto expected = inspectPendingRelease (trace, old, identity);
    const auto since = trace.count;
    MSG deferred {};
    // The pinned hook tests its callback wParam for exact PM_REMOVE equality.
    trace.test.require (PeekMessageW (&deferred, old.hwnd(), WM_KEYUP, WM_KEYUP, PM_REMOVE) != FALSE,
                        "removed the original release through JUCE's existing native hook");
    const auto* original = trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "hook-remove") && sameEnvelope (row.event, expected);
    });
    const auto* forwarded = trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "hook-forwarded") && sameEnvelope (row.event, expected);
    });
    const auto* consumed = trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "hook-consumed") && sameEnvelope (row.event, expected);
    });
    trace.test.require (original != nullptr && original->event.hookFlags == PM_REMOVE
                        && original->event.nativeFocus == old.hwnd()
                        && (original->event.pending & heldBit (identity)) != 0,
                        "same-hook release first entered with the old real peer and hold active");
    if (consumed != nullptr)
    {
        std::printf ("Win32 deferred-forward premise=hook-consumed held-key=0x%x original-tag=0x%llx\n",
                     identity == mainReturn ? 0x1c : 0xe01c, static_cast<unsigned long long> (tag));
        trace.test.require (forwarded == nullptr && consumed->event.hookFlags == PM_REMOVE
                            && (consumed->event.pending & heldBit (identity)) == 0
                            && consumed->event.order > original->event.order
                            && deferred.hwnd == nullptr && deferred.message == WM_USER,
                            "exact old release was admitted and replaced by JUCE without a later dispatch");
        return;
    }
    trace.test.require (forwarded != nullptr && forwarded->event.hookFlags == PM_REMOVE
                       && (forwarded->event.pending & heldBit (identity)) == 0
                       && forwarded->event.order > original->event.order,
                       "same-hook release admitted before native continuation");
    if (! sameEnvelope (deferred, expected))
    {
        std::printf ("Win32 deferred-forward premise=changed-after-juce-forward hwnd=%p msg=0x%x time=%lu\n",
                     static_cast<void*> (deferred.hwnd), deferred.message, deferred.time);
        return;
    }
    transferFocusWithoutRetrieval (trace, old, other);
    auto& current = samePeer ? old : other;
    focusEditorShell (trace, current);
    const auto newest = trace.count;
    (void) input.send (current, identity, true, requestSameTime ? expected.time : 0);
    const auto* down = awaitNativeTransition (trace, newest, current.hwnd(), identity, true);
    const auto newOrder = down->event.order;
    const auto newTime = down->hasDispatch ? down->dispatch.time : down->event.time;
    trace.test.require ((trace.last().pending & heldBit (identity)) != 0 && newOrder > forwarded->event.order,
                        "later physical down established a newer hold before forwarding the earlier release");
    const juce::String name = juce::String (samePeer ? "Windows deferred same " : "Windows deferred other ")
                            + (identity == mainReturn ? "main z" : "keypad z");
    const auto path = current.file (name);
    current.width (0.25f);
    trace.test.require (current.processor.getPresets().saveUser (name) == anamorph::PresetManager::OpResult::completed,
                        "seeded the deferred-forward case's intended existing preset");
    const auto seed = current.bytes (path);
    current.width (0.75f);
    current.openDialog (name);
    const auto before = current.effects();
    const auto late = trace.count;
    {
        const juce::ScopedValueSetter<const MSG*> dispatch (trace.test.dispatchingMessage, &deferred);
        DispatchMessageW (&deferred);
    }
    const auto* lateEntry = trace.find (late, [&] (const auto& row) {
        return row.hasDispatch && sameEnvelope (row.dispatch, expected) && atPoint (row.event, "wndproc-enter")
            && row.event.targetWindow == old.hwnd() && row.event.nativeFocus == current.hwnd();
    });
    trace.test.require (lateEntry != nullptr && lateEntry->event.order >= newOrder,
                        "later WndProc entry carried the exact saved original envelope after the newer admission");
    const auto preserved = (trace.last().pending & heldBit (identity)) != 0;
    std::printf ("Win32 deferred-forward same-peer=%d same-time-request=%d same-time-observed=%d "
                 "old-time=%lu newer-time=%u newer-hold=%s original-tag=0x%llx\n",
                 samePeer, requestSameTime, expected.time == newTime, expected.time, static_cast<unsigned> (newTime),
                 preserved ? "preserved" : "cleared-in-baseline", static_cast<unsigned long long> (tag));
    trace.test.saveFences();
    trace.test.require (current.effects() == before && current.bytes (path) == seed && current.field->isShowing(),
                        "forwarded release itself crossed both Save boundaries without a Save");
    (void) probeCompanion (trace, input, current, identity, name, seed, before, "deferred-forward", preserved);
}

void filteredFirstRemoval (FormerFocusTrace& trace, TestInputStream& input, Window& a, Window& b,
                           unsigned identity, bool useHook)
{
    const juce::String name = identity == mainReturn ? "Windows filtered main z" : "Windows filtered keypad z";
    const auto path = a.file (name);
    a.width (0.25f);
    trace.test.require (a.processor.getPresets().saveUser (name) == anamorph::PresetManager::OpResult::completed,
                        "seeded the filtered-removal case's existing preset");
    const auto seed = a.bytes (path);
    a.width (0.75f);
    focusEditorShell (trace, a);
    injectAndObserve (trace, input, a, identity, true);
    a.openDialog (name);
    const auto before = a.effects();
    const auto tag = input.send (a, identity, false);
    const auto older = inspectPendingRelease (trace, a, identity);
    const auto since = trace.count;
    transferFocusWithoutRetrieval (trace, a, b);
    transferFocusWithoutRetrieval (trace, b, a);
    a.field->grabKeyboardFocus();
    const auto newerTag = input.send (a, identity, true, older.time);
    MSG newer {};
    const auto deadline = juce::Time::getMillisecondCounterHiRes() + 1000.0;
    bool retrieved = false;
    while (! retrieved && juce::Time::getMillisecondCounterHiRes() < deadline)
    {
        retrieved = PeekMessageW (&newer, a.hwnd(), WM_KEYDOWN, WM_KEYDOWN, PM_REMOVE) != FALSE;
        if (! retrieved) MsgWaitForMultipleObjectsEx (0, nullptr, 10, QS_INPUT, MWMO_INPUTAVAILABLE);
    }
    if (retrieved)
    {
        TranslateMessage (&newer);
        const juce::ScopedValueSetter<const MSG*> dispatch (trace.test.dispatchingMessage, &newer);
        DispatchMessageW (&newer);
    }
    const auto* down = trace.find (since, [&] (const auto& row) {
        const auto& e = row.event;
        return e.nativeFocus == a.hwnd() && e.targetWindow == a.hwnd()
            && matchesReturn (e.message, e.key, e.flags, identity, true)
            && (atPoint (e, "hook-remove") || (atPoint (e, "wndproc-enter") && row.hasDispatch));
    });
    const auto firstPostDown = trace.count;
    const auto olderAdmission = [&] {
        return trace.find (since, [&] (const auto& row) {
            return (atPoint (row.event, "hook-remove") && sameEnvelope (row.event, older))
                || (atPoint (row.event, "wndproc-enter") && row.hasDispatch && sameEnvelope (row.dispatch, older));
        });
    };
    MSG stillQueued {};
    const auto oldStillQueued = PeekMessageW (&stillQueued, a.hwnd(), WM_KEYUP, WM_KEYUP, PM_NOREMOVE) != FALSE
                                && sameEnvelope (older, stillQueued);
    const auto pendingBeforeOld = trace.last().pending & heldBit (identity);
    const auto controlled = retrieved && down != nullptr && oldStillQueued && olderAdmission() == nullptr && pendingBeforeOld != 0;
    (void) trace.test.pumpUntil ([&] { return olderAdmission() != nullptr; });
    const auto* up = olderAdmission();
    const auto preserved = (trace.last().pending & heldBit (identity)) != 0;
    const auto firstAfterNewer = controlled && up != nullptr && up >= &trace.rows[firstPostDown] && up->event.nativeFocus == a.hwnd();
    std::printf ("Win32 filtered-first-removal route=%s premise=%s newer-retrieved=%d old-still-queued=%d "
                 "old-tag=0x%llx newer-tag=0x%llx old-time=%lu newer-time=%u older-tag-matches=%d "
                 "newer-tag-matches=%d same-time-observed=%d pending-before=%u pending-after=%d\n",
                 useHook ? "hook" : "wndproc", firstAfterNewer ? "observed" : "not-observed",
                 retrieved, oldStillQueued, static_cast<unsigned long long> (tag), static_cast<unsigned long long> (newerTag),
                 older.time, down != nullptr ? down->event.time : 0u, up != nullptr && up->event.extraInfo == tag,
                 down != nullptr && down->event.extraInfo == newerTag, down != nullptr && down->event.time == older.time,
                 pendingBeforeOld, preserved);
    trace.test.saveFences();
    trace.test.require (a.effects() == before && a.bytes (path) == seed && a.field->isShowing(),
                        "filtered down and original release themselves did not Save");
    if (firstAfterNewer)
        (void) probeCompanion (trace, input, a, identity, name, seed, before, "filtered-first-removal", preserved);
    else
    {
        injectAndObserve (trace, input, a, identity, false);
        finishOneSave (trace, input, a, identity, name, seed);
    }
}
