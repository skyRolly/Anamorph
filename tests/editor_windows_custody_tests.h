// Included by the State tool with the Windows custody trace controls.
// All injection addresses the foreground HWND owned by this test thread.

struct WindowsCustodyTrace
{
    using Event = juce::detail::WindowsConfirmationTrace;
    struct Row
    {
        Event event {};
        MSG dispatch {};
        bool hasDispatch = false;
        bool asyncChord = false, queuedChord = false;
    };

    explicit WindowsCustodyTrace (Fixture& fixture) : test (fixture)
    {
        juce::detail::setWindowsConfirmationTraceForTesting ([] (void* raw, const Event& event) noexcept {
            auto& self = *static_cast<WindowsCustodyTrace*> (raw);
            if (self.count == self.rows.size()) { self.overflow = true; return; }
            auto& row = self.rows[self.count++];
            row.event = event;
            if (event.message == WM_KEYDOWN && event.key == VK_SPACE)
            {
                row.asyncChord = (GetAsyncKeyState (VK_CONTROL) & GetAsyncKeyState (VK_SHIFT) & 0x8000) != 0;
                row.queuedChord = (GetKeyState (VK_CONTROL) & GetKeyState (VK_SHIFT) & 0x8000) != 0;
            }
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

    ~WindowsCustodyTrace() { juce::detail::setWindowsConfirmationTraceForTesting (nullptr, nullptr); }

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

// Return aliases carry the extended flag. These three distinct identifiers
// are the actual scan codes of the Space chord on the owned test desktop.
constexpr unsigned spaceScan = 0x39, ctrlScan = 0x1d, shiftScan = 0x2a;
constexpr unsigned scanFor (unsigned identity)
{
    return identity == mainReturn || identity == keypadEnter ? 0x1cu : identity;
}

constexpr unsigned heldBit (unsigned identity)
{
    switch (identity)
    {
        case mainReturn:  return 1u;
        case keypadEnter: return 2u;
        case spaceScan:   return 4u;
        case ctrlScan:    return 8u;
        case shiftScan:   return 16u;
        default:          return 0u;
    }
}

constexpr UINT keyMessageFor (bool down) noexcept
{
    return static_cast<UINT> (down ? WM_KEYDOWN : WM_KEYUP);
}

bool matchesReturn (UINT message, WPARAM key, LPARAM flags, unsigned identity, bool down)
{
    constexpr unsigned mask = (0x1ffu << 16) | (1u << 31);
    return message == keyMessageFor (down) && key == VK_RETURN
        && (static_cast<unsigned> (flags) & mask) == (static_cast<unsigned> (keyFlags (identity, down)) & mask);
}

bool matchesInput (const WindowsCustodyTrace::Event& event, unsigned identity, bool down)
{
    if (identity == mainReturn || identity == keypadEnter)
        return matchesReturn (event.message, event.key, event.flags, identity, down);

    const auto vk = identity == spaceScan ? VK_SPACE : (identity == ctrlScan ? VK_CONTROL : VK_SHIFT);
    return event.key == static_cast<WPARAM> (vk) && event.message == keyMessageFor (down)
        && ((static_cast<unsigned> (event.flags) >> 16) & 0x1ffu) == identity;
}

bool sameEnvelope (const MSG& a, const MSG& b)
{
    return a.hwnd == b.hwnd && a.message == b.message && a.wParam == b.wParam && a.lParam == b.lParam
        && a.time == b.time && a.pt.x == b.pt.x && a.pt.y == b.pt.y;
}

bool sameEnvelope (const WindowsCustodyTrace::Event& event, const MSG& message)
{
    return event.originalMessage && event.targetWindow == message.hwnd && event.message == message.message
        && event.key == message.wParam && event.flags == message.lParam && event.time == message.time
        && event.pointX == message.pt.x && event.pointY == message.pt.y;
}

bool atPoint (const WindowsCustodyTrace::Event& event, const char* point)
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
    TestInputStream (Window& recoveryWindow, WindowsCustodyTrace& traceToObserve, bool& cleanupFailed)
        : recovery (recoveryWindow), trace (traceToObserve), cleanupBlocked (cleanupFailed) {}

    ~TestInputStream() noexcept
    {
        try
        {
            cleanHeldKeys();
        }
        catch (...)
        {
            blockCleanup ("native cleanup dispatch failed");
        }
    }

    void blockCleanup (const char* reason) noexcept
    {
        cleanupBlocked = true;
        std::fprintf (stderr, "Windows custody cleanup blocked: %s; held mask=%u\n", reason, held);
    }

    void cleanHeldKeys()
    {
        for (const auto identity : { mainReturn, keypadEnter, spaceScan, shiftScan, ctrlScan })
        {
            const auto bit = heldBit (identity);
            if ((held & bit) == 0) continue;

            const auto window = recovery.hwnd();
            if (window != nullptr && ! ownsForeground (window))
            {
                SetForegroundWindow (window);
                SetFocus (window);
            }
            if (! ownsForeground (window))
            {
                blockCleanup ("could not reacquire the owned foreground HWND");
                return;
            }

            const auto since = trace.count;
            const auto tag = ++serial;
            if (insert (identity, false, tag, 0) != 1)
            {
                blockCleanup ("SendInput rejected an owned key-up");
                continue;
            }
            held &= ~bit;
            const auto delivered = [&] {
                return trace.find (since, [&] (const auto& row) {
                    const auto& e = row.event;
                    return e.targetWindow == window && e.extraInfo == tag && e.sourceAvailable && e.origin == IMO_INJECTED
                        && matchesInput (e, identity, false)
                        && (atPoint (e, "hook-remove") || atPoint (e, "wndproc-enter"));
                }) != nullptr;
            };
            if (! recovery.test.pumpUntil (delivered))
            {
                blockCleanup ("matching cleanup key-up was not observed on the owned HWND");
                continue;
            }
            std::fprintf (stderr, "Windows custody cleanup released: hwnd=%p key=0x%x tag=0x%llx\n",
                          static_cast<void*> (window), identity, static_cast<unsigned long long> (tag));
        }
    }

    ULONG_PTR send (Window& target, unsigned identity, bool down, DWORD stamp = 0)
    {
        target.test.require (ownsForeground (target.hwnd()), "SendInput target is this test thread's owned foreground HWND");
        const auto tag = ++serial;
        const auto inserted = insert (identity, down, tag, stamp);
        std::printf ("Win32 SendInput hwnd=%p thread=%lu focus=%p tag=0x%llx scan=0x%x extended=%d down=%d "
                     "requested-time=%lu accepted=%u\n", static_cast<void*> (target.hwnd()), GetCurrentThreadId(),
                     static_cast<void*> (GetFocus()), static_cast<unsigned long long> (tag), scanFor (identity), identity == keypadEnter,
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
        input.ki.wScan = static_cast<WORD> (scanFor (identity));
        input.ki.dwFlags = KEYEVENTF_SCANCODE | (identity == keypadEnter ? KEYEVENTF_EXTENDEDKEY : 0u)
                          | (down ? 0u : KEYEVENTF_KEYUP);
        input.ki.time = stamp;
        input.ki.dwExtraInfo = tag;
        return SendInput (1, &input, static_cast<int> (sizeof input));
    }

    Window& recovery;
    WindowsCustodyTrace& trace;
    bool& cleanupBlocked;
    ULONG_PTR serial = 0x26150000u;
    unsigned held = 0;
};

void transferFocusWithoutRetrieval (WindowsCustodyTrace& trace, Window& from, Window& to)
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

MSG inspectPendingRelease (WindowsCustodyTrace& trace, Window& owner, unsigned identity)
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

bool tracedInput (const WindowsCustodyTrace::Event& event, ULONG_PTR tag)
{
    return event.extraInfo == tag && event.sourceAvailable && event.origin == IMO_INJECTED;
}

bool atQueueIngress (const WindowsCustodyTrace::Row& row, bool useHook, UINT removalFlags = PM_REMOVE)
{
    return useHook ? atPoint (row.event, "hook-remove") && row.event.hookFlags == removalFlags
                   : atPoint (row.event, "wndproc-enter") && row.hasDispatch;
}

DWORD nativeTime (const WindowsCustodyTrace::Row& row)
{
    return row.hasDispatch ? row.dispatch.time : static_cast<DWORD> (row.event.time);
}

void waitForLaterTick (Fixture& test, DWORD older)
{
    const auto deadline = juce::Time::getMillisecondCounterHiRes() + 1000.0;
    while (static_cast<std::int32_t> (GetTickCount() - older) <= 0)
    {
        test.require (juce::Time::getMillisecondCounterHiRes() < deadline, "bounded wait reached a distinct native tick");
        Sleep (1);
    }
}

const WindowsCustodyTrace::Row& injectAndObserve (WindowsCustodyTrace& trace, TestInputStream& input, Window& target,
                                                 unsigned identity, bool down, DWORD stamp = 0)
{
    const auto since = trace.count;
    const auto tag = input.send (target, identity, down, stamp);
    const auto useHook = trace.test.dispatchMode == Fixture::Dispatch::hostPump;
    const auto useSystemPump = trace.test.dispatchMode == Fixture::Dispatch::juceSystemPump;
    const auto matches = [&] (const auto& e) {
        return tracedInput (e, tag) && e.targetWindow == target.hwnd() && e.nativeFocus == target.hwnd()
            && matchesReturn (e.message, e.key, e.flags, identity, down);
    };
    const auto delivered = [&] {
        return trace.find (since, [&] (const auto& row) {
            const auto& e = row.event;
            return matches (e) && (useSystemPump ? atPoint (e, "admit-exit") && e.originalMessage && ! row.hasDispatch
                                                 : atQueueIngress (row, useHook));
        });
    };
    trace.test.require (trace.test.pumpUntil ([&] { return delivered() != nullptr; }), "tagged physical transition reached the selected native ingress");
    if (useSystemPump)
    {
        const auto* entered = trace.find (since, [&] (const auto& row) {
            return atPoint (row.event, "admit-enter") && row.event.originalMessage && ! row.hasDispatch && matches (row.event);
        });
        trace.test.require (entered != nullptr && entered < delivered() && nativeTime (*entered) == nativeTime (*delivered()),
                            "JUCE GetMessage pump admitted the exact original without fixture dispatch");
    }
    return *delivered();
}

const WindowsCustodyTrace::Row& releaseLater (WindowsCustodyTrace& trace, TestInputStream& input, Window& window,
                                              unsigned identity, const WindowsCustodyTrace::Row& prior)
{
    waitForLaterTick (trace.test, nativeTime (prior));
    const auto& release = injectAndObserve (trace, input, window, identity, false);
    trace.test.require (static_cast<std::int32_t> (nativeTime (release) - nativeTime (prior)) > 0,
                        "genuine matching release had a strictly later original native time");
    return release;
}

void focusEditorShell (WindowsCustodyTrace& trace, Window& window)
{
    trace.test.require (window.focus(), "test window reacquired native focus");
    window.frame->setWantsKeyboardFocus (true);
    window.frame->grabKeyboardFocus();
    trace.test.require (juce::Component::getCurrentlyFocusedComponent() == window.frame.get(),
                        "JUCE shell focus belongs to this peer before opening Save");
}

struct SaveWitness
{
    SaveWitness (Window& target, juce::String presetName) : window (target), name (std::move (presetName)), path (window.file (name))
    {
        window.width (0.25f);
        window.test.require (window.processor.getPresets().saveUser (name) == anamorph::PresetManager::OpResult::completed,
                             "seeded intended existing preset before the native schedule");
        seed = window.bytes (path);
        window.width (0.75f);
        width = widthBits();
        files = fileCount();
    }

    void open()
    {
        window.openDialog (name);
        prior = window.effects();
    }

    void requireNoSave() const
    {
        window.test.saveFences();
        window.test.require (window.effects() == prior && window.bytes (path) == seed && fileCount() == files,
                             "both Save boundaries left callbacks, bytes, file count and metadata untouched");
        window.test.require (window.field->isShowing() && window.field->getText() == name && widthBits() == width
                             && window.processor.getPresets().currentName() == name && window.processor.getPresets().isDirty(),
                             "the intended dialog and current unsaved Width remained intact");
    }

    void finish (WindowsCustodyTrace& trace, TestInputStream& input, unsigned identity) const
    {
        window.field->setText (name.dropLastCharacters (1), false);
        window.field->moveCaretToEnd();
        window.queue (WM_CHAR, 'z', keyFlags (mainReturn, true, false, 0x2c));
        if (window.test.dispatchMode == Fixture::Dispatch::juceSystemPump)
            window.test.saveFences();
        else
            window.test.nativeFence (window.hwnd());
        window.test.require (window.test.pumpUntil ([&] { return window.field->getText() == name; }),
                             "queued text reached the actual Save field before confirmation");
        waitForLaterTick (window.test, GetTickCount());
        const auto& down = injectAndObserve (trace, input, window, identity, true);
        window.test.require ((static_cast<unsigned> (down.event.flags) & (1u << 30)) == 0,
                             "later distinct native confirmation was a fresh down");
        (void) releaseLater (trace, input, window, identity, down);
        window.awaitSave (path, prior, &seed);
        verifySaved();
    }

    void verifySaved() const
    {
        window.test.saveFences();
        window.test.require (window.effects() == Window::oneSave (prior) && window.bytes (path) != seed
                             && fileCount() == files && window.processor.getPresets().currentName() == name,
                             "one later Save wrote the exact queued name and one metadata update");
        window.width (0.125f);
        window.test.require (window.processor.getPresets().loadFile (path) == anamorph::PresetManager::OpResult::completed
                             && widthBits() == width, "later Save reopened with the exact edited Width bits");
    }

    std::uint32_t widthBits() const
    {
        return std::bit_cast<std::uint32_t> (window.processor.getAPVTS().getParameter (pid::width)->getValue());
    }

    int fileCount() const
    {
        return path.getParentDirectory().findChildFiles (juce::File::findFiles, false, "*.anamorph").size();
    }

    Window& window;
    juce::String name;
    juce::File path;
    juce::MemoryBlock seed;
    Window::Effects prior {};
    std::uint32_t width = 0;
    int files = 0;
};

const char* physicalName (unsigned identity)
{
    return identity == mainReturn ? "main" : "keypad";
}

void focusRetarget (WindowsCustodyTrace& trace, TestInputStream& input, Window& a, Window& b,
                    unsigned identity, bool useHook)
{
    SaveWitness save (a, juce::String ("Windows retarget ") + physicalName (identity) + " z");
    focusEditorShell (trace, a);
    const auto& down = injectAndObserve (trace, input, a, identity, true);
    save.open();
    auto* target = dynamic_cast<juce::detail::AnamorphWindowsConfirmationTarget*> (a.field);
    trace.test.require (target != nullptr && (trace.last().pending & heldBit (identity)) != 0,
                        "opening event established the corresponding held identity");
    const auto generation = target->getWindowsConfirmationGeneration();
    waitForLaterTick (trace.test, nativeTime (down));
    const auto tag = input.send (a, identity, false);
    const auto queued = inspectPendingRelease (trace, a, identity);
    const auto since = trace.count;
    transferFocusWithoutRetrieval (trace, a, b);
    const auto atB = [&] {
        return trace.find (since, [&] (const auto& row) {
            const auto& e = row.event;
            return atQueueIngress (row, useHook) && e.nativeFocus == b.hwnd() && e.targetWindow == b.hwnd()
                && tracedInput (e, tag) && nativeTime (row) == queued.time
                && matchesReturn (e.message, e.key, e.flags, identity, false);
        });
    };
    trace.test.require (trace.test.pumpUntil ([&] { return atB() != nullptr; }),
                        "same tagged release retargeted from the pending former HWND to the focused peer");
    std::printf ("Windows custody premise: focus-retarget alias=%s\n", physicalName (identity));
    trace.test.require ((trace.last().pending & heldBit (identity)) == 0,
                        "later original retargeted release retired the old physical hold");
    trace.test.require (a.focus(), "original HWND regained focus before subsequent Save");
    a.field->grabKeyboardFocus();
    trace.test.require (trace.test.pumpUntil ([&] { return a.field->hasKeyboardFocus (false); })
                        && target->getWindowsConfirmationGeneration() == generation,
                        "same dialog generation retained its Save field after focus transfer");
    save.requireNoSave();
    save.finish (trace, input, identity);
}

void rejectCompanionAndLand (WindowsCustodyTrace& trace, TestInputStream& input, SaveWitness& save, unsigned heldIdentity,
                             bool requireMissingPrevDown)
{
    auto& window = save.window;
    const auto companion = heldIdentity == mainReturn ? keypadEnter : mainReturn;
    const auto& itsDown = injectAndObserve (trace, input, window, companion, true);
    trace.test.require ((trace.last().pending & (heldBit (heldIdentity) | heldBit (companion))) == 3u,
                        "both original physical identities were held during the rejected companion press");
    const auto& itsUp = releaseLater (trace, input, window, companion, itsDown);
    trace.test.require (trace.last().pending == heldBit (heldIdentity), "companion's release retired only its own physical bit");
    save.requireNoSave();
    const auto& up = releaseLater (trace, input, window, heldIdentity, itsUp);
    const auto prevDown = (static_cast<unsigned> (up.event.flags) & (1u << 30)) != 0;
    if (requireMissingPrevDown)
        trace.test.require (! prevDown, "native matching-release premise has previous logical state up");
    std::printf ("Windows custody premise: matching-release prev-down=%d alias=%s\n", prevDown, physicalName (heldIdentity));
    trace.test.require ((trace.last().pending & heldBit (heldIdentity)) == 0,
                        "genuine matching release retired the remaining physical hold");
    save.requireNoSave();
    save.finish (trace, input, heldIdentity);
}

void deferredHookForward (WindowsCustodyTrace& trace, TestInputStream& input, Window& old, Window& other,
                          unsigned identity, bool samePeer)
{
    focusEditorShell (trace, old);
    const auto& oldDown = injectAndObserve (trace, input, old, identity, true);
    waitForLaterTick (trace.test, nativeTime (oldDown));
    const auto tag = input.send (old, identity, false);
    const auto expected = inspectPendingRelease (trace, old, identity);
    const auto since = trace.count;
    MSG deferred {};
    trace.test.require (PeekMessageW (&deferred, old.hwnd(), WM_KEYUP, WM_KEYUP, PM_REMOVE) != FALSE,
                        "old release removed through JUCE's exact native hook");
    const auto* original = trace.find (since, [&] (const auto& row) {
        return atQueueIngress (row, true) && tracedInput (row.event, tag) && sameEnvelope (row.event, expected);
    });
    const auto* forwarded = trace.find (since, [&] (const auto& row) {
        return atPoint (row.event, "hook-forwarded") && sameEnvelope (row.event, expected);
    });
    trace.test.require (original != nullptr && original->event.nativeFocus == old.hwnd()
                        && (original->event.pending & heldBit (identity)) != 0,
                        "original hook received the matching release while the old live peer owned focus");
    trace.test.require (forwarded != nullptr && sameEnvelope (deferred, expected)
                        && (forwarded->event.pending & heldBit (identity)) == 0
                        && forwarded->event.order > original->event.order,
                        "hook admitted the original and returned the unchanged release through ordinary host forwarding");

    transferFocusWithoutRetrieval (trace, old, other);
    auto& current = samePeer ? old : other;
    focusEditorShell (trace, current);
    SaveWitness save (current, juce::String (samePeer ? "Windows deferred same " : "Windows deferred other ")
                              + physicalName (identity) + " z");
    const auto& down = injectAndObserve (trace, input, current, identity, true, samePeer ? expected.time : 0);
    const auto newOrder = trace.last().order;
    trace.test.require ((trace.last().pending & heldBit (identity)) != 0 && newOrder > forwarded->event.order,
                        "genuine later down established a newer hold before the old copy's dispatch");
    if (samePeer)
        trace.test.require (nativeTime (down) == expected.time, "same-peer down shared the controlled original release tick");
    save.open();
    const auto late = trace.count;
    {
        // This raw WndProc delivery deliberately bypasses any original ingress scope.
        const juce::ScopedValueSetter<const MSG*> replay (trace.test.dispatchingMessage, &deferred);
        DispatchMessageW (&deferred);
    }
    const auto* lateEntry = trace.find (late, [&] (const auto& row) {
        return row.hasDispatch && sameEnvelope (row.dispatch, expected) && atPoint (row.event, "wndproc-enter")
            && row.event.targetWindow == old.hwnd() && row.event.nativeFocus == current.hwnd()
            && ! row.event.originalMessage;
    });
    trace.test.require (lateEntry != nullptr && lateEntry->event.order >= newOrder,
                        "later WndProc received the exact original host-forwarded copy after the newer down");
    std::printf ("Windows custody premise: deferred-forward same-peer=%d alias=%s\n", samePeer, physicalName (identity));
    trace.test.require ((trace.last().pending & heldBit (identity)) != 0 && trace.last().order == lateEntry->event.order,
                        "unbound deferred release preserved the newer physical hold");
    save.requireNoSave();
    rejectCompanionAndLand (trace, input, save, identity, ! samePeer);
}

void filteredFirstRemoval (WindowsCustodyTrace& trace, TestInputStream& input, Window& a, Window& b,
                           unsigned identity, bool useHook, UINT removalFlags = PM_REMOVE)
{
    const auto flagged = removalFlags != PM_REMOVE;
    SaveWitness save (a, juce::String (flagged ? "Windows flagged filter " : "Windows filtered ") + physicalName (identity) + " z");
    focusEditorShell (trace, a);
    const auto& firstDown = injectAndObserve (trace, input, a, identity, true);
    save.open();
    waitForLaterTick (trace.test, nativeTime (firstDown));
    const auto tag = input.send (a, identity, false);
    const auto older = inspectPendingRelease (trace, a, identity);
    const auto since = trace.count;
    transferFocusWithoutRetrieval (trace, a, b);
    transferFocusWithoutRetrieval (trace, b, a);
    a.field->grabKeyboardFocus();
    const auto newerTag = input.send (a, identity, true, older.time);
    MSG newer {};
    const auto deadline = juce::Time::getMillisecondCounterHiRes() + 1000.0;
    while (! PeekMessageW (&newer, a.hwnd(), WM_KEYDOWN, WM_KEYDOWN, removalFlags))
    {
        trace.test.require (juce::Time::getMillisecondCounterHiRes() < deadline, "later physical down reached the filtered queue");
        MsgWaitForMultipleObjectsEx (0, nullptr, 10, QS_INPUT, MWMO_INPUTAVAILABLE);
    }
    trace.test.dispatchNative (newer);
    const auto* down = trace.find (since, [&] (const auto& row) {
        const auto& e = row.event;
        return atQueueIngress (row, useHook, removalFlags) && tracedInput (e, newerTag) && e.nativeFocus == a.hwnd()
            && e.targetWindow == a.hwnd() && matchesReturn (e.message, e.key, e.flags, identity, true);
    });
    const auto olderAdmission = [&] {
        return trace.find (since, [&] (const auto& row) {
            return atQueueIngress (row, useHook) && tracedInput (row.event, tag)
                && (useHook ? sameEnvelope (row.event, older) : sameEnvelope (row.dispatch, older));
        });
    };
    MSG stillQueued {};
    trace.test.require (down != nullptr && nativeTime (*down) == older.time
                        && (static_cast<unsigned> (down->event.flags) & (1u << 30)) != 0
                        && (trace.last().pending & heldBit (identity)) != 0,
                        "tagged repeat-shaped later down established the equal-time newer hold");
    trace.test.require (PeekMessageW (&stillQueued, a.hwnd(), WM_KEYUP, WM_KEYUP, PM_NOREMOVE) != FALSE
                        && sameEnvelope (older, stillQueued) && olderAdmission() == nullptr,
                        "exact older release remained queued and unseen after the filtered newer admission");
    const auto firstPostDown = trace.count;
    trace.test.require (trace.test.pumpUntil ([&] { return olderAdmission() != nullptr; }),
                        "older release reached its first original removal after the newer down");
    const auto* up = olderAdmission();
    trace.test.require (up != nullptr && up >= trace.rows.data() + firstPostDown && up->event.nativeFocus == a.hwnd(),
                        "both tagged transitions reached the required ingress in filtered removal order");
    std::printf ("Windows custody premise: filtered-first-removal alias=%s flags=0x%x\n", physicalName (identity), removalFlags);
    trace.test.require ((trace.last().pending & heldBit (identity)) != 0,
                        "stale first-removed release preserved the newer physical hold");
    save.requireNoSave();
    rejectCompanionAndLand (trace, input, save, identity, false);
}

void chordTransition (WindowsCustodyTrace& trace, TestInputStream& input, Window& window, unsigned scan, bool down)
{
    auto& test = trace.test;
    if (scan == spaceScan)
        waitForLaterTick (test, GetTickCount());
    const auto from = trace.count;
    const auto tag = input.send (window, scan, down);
    test.require (test.pumpUntil ([&] {
        return trace.find (from, [&] (const auto& row) {
            const auto& e = row.event;
            return tracedInput (e, tag) && matchesInput (e, scan, down)
                && e.targetWindow == window.hwnd() && (atPoint (e, "hook-remove") || atPoint (e, "wndproc-enter"));
        }) != nullptr;
    }), "owned modifier or Space transition reached this window");
}

// Open the actual prompt from the focused Save button, not the name field.
// The hook and the JUCE pump must see Space up in order, even though the
// focused component has changed in between.
void checkSpaceOpener (WindowsCustodyTrace& trace, TestInputStream& input, Window& window, unsigned identity)
{
    auto& test = trace.test;
    SaveWitness save (window, juce::String ("Space opener ") + physicalName (identity));
    focusEditorShell (trace, window);
    save.open();
    auto& button = test.requireComponent (
        findComponent<juce::Button> (window.editor(), [] (const auto& b) { return b.getButtonText() == "Save"; }),
        "actual Save action for the keyboard opener");
    button.grabKeyboardFocus();
    test.require (button.hasKeyboardFocus (false), "the shortcut targets Save");
    chordTransition (trace, input, window, ctrlScan, true);
    chordTransition (trace, input, window, shiftScan, true);
    chordTransition (trace, input, window, spaceScan, true);
    test.require (test.pumpUntil ([&] { return ! window.field->isShowing(); }), "Save shortcut reached replacement");
    test.saveFences();
    const presetChoice::Buttons choice (*window.field);
    const auto [r, c, a, w, m] = save.prior;
    const auto unchanged = [&] {
        test.saveFences();
        test.require (window.effects() == Window::Effects { r, c + 1, a, w, m }
                      && window.bytes (save.path) == save.seed && save.fileCount() == save.files
                      && choice.matches (save.name) && choice.replace->hasKeyboardFocus (false)
                      && save.widthBits() == save.width && window.processor.getPresets().isDirty(),
                      "Space opener: one Save click but no field Return, capture, write or metadata change");
    };
    unchanged();
    chordTransition (trace, input, window, shiftScan, false);
    chordTransition (trace, input, window, ctrlScan, false);
    test.require (trace.last().pending == heldBit (spaceScan) && (GetAsyncKeyState (VK_SPACE) & 0x8000) != 0,
                  "Space remains held after releasing its modifiers");

    // An unbound WndProc message has no custody.
    SendMessageW (window.hwnd(), WM_KEYUP, VK_SPACE, keyFlags (mainReturn, false, false, spaceScan));
    waitForLaterTick (test, GetTickCount());
    const auto& overlap = injectAndObserve (trace, input, window, identity, true);
    unchanged();
    test.require (trace.last().pending == (heldBit (spaceScan) | heldBit (identity)),
                  "overlapping Return joined the Space hold despite an unbound release");
    (void) releaseLater (trace, input, window, identity, overlap);
    unchanged();
    test.require (trace.last().pending == heldBit (spaceScan), "Return up cannot release Space");
    chordTransition (trace, input, window, spaceScan, false);
    test.require (trace.last().pending == 0, "the original Space release retired its own hold");
    unchanged();

    waitForLaterTick (test, GetTickCount());
    const auto& fresh = injectAndObserve (trace, input, window, identity, true);
    (void) releaseLater (trace, input, window, identity, fresh);
    test.saveFences();
    test.require (window.effects() == Window::Effects { r, c + 1, a + 1, w + 1, m + 1 }
                  && choice.replace == nullptr && choice.cancel == nullptr && ! window.field->isShowing()
                  && window.bytes (save.path) != save.seed && save.fileCount() == save.files
                  && window.processor.getPresets().currentName() == save.name,
                  "one fresh Return after Space up saved only the intended preset");
    window.width (0.125f);
    test.require (window.processor.getPresets().loadFile (save.path) == anamorph::PresetManager::OpResult::completed
                  && save.widthBits() == save.width, "fresh Save restored the edited Width bits");
    std::printf ("Replace Space opener: alias=%s held-rejected=1 released-saves=1\n", physicalName (identity));
}

// Require delivery at the actual focused choice. In particular, a missing
// WM_CHAR or a swallowed raw Space must never make the negative pass.
void checkReplacementKeys (WindowsCustodyTrace& trace, TestInputStream& input, Window& window,
                           unsigned identity, bool viaSpace)
{
    auto& test = trace.test;
    SaveWitness save (window, juce::String ("Replace ") + physicalName (identity) + (viaSpace ? " chord" : " return"));
    focusEditorShell (trace, window);
    save.open();
    waitForLaterTick (test, GetTickCount());
    const auto& opener = injectAndObserve (trace, input, window, identity, true);
    test.saveFences();
    const presetChoice::Buttons choice (*window.field);
    const auto [r, c, a, w, m] = save.prior;
    const auto unchanged = [&] {
        test.saveFences();
        test.require (choice.matches (save.name) && choice.replace->hasKeyboardFocus (false)
                      && window.effects() == Window::Effects { r + 1, c + 1, a, w, m }
                      && window.bytes (save.path) == save.seed && save.fileCount() == save.files
                      && save.widthBits() == save.width && window.processor.getPresets().isDirty(),
                      "choice retained focus, edited sound, bytes and zero capture, write or metadata effects");
    };
    unchanged();
    const auto& repeat = injectAndObserve (trace, input, window, identity, true);
    test.require (nativeTime (repeat) >= nativeTime (opener)
                  && (static_cast<unsigned> (repeat.event.flags) & (1u << 30)) != 0,
                  "held opener repeated on the focused choice");
    unchanged();
    (void) releaseLater (trace, input, window, identity, repeat);

    if (viaSpace)
    {
        struct Witness final : juce::KeyListener
        {
            explicit Witness (juce::Button& b) : target (&b) { b.addKeyListener (this); }
            ~Witness() override { if (target != nullptr) target->removeKeyListener (this); }

            bool keyPressed (const juce::KeyPress& k, juce::Component* source) override
            {
                if (source == target.getComponent() && k.isKeyCode (juce::KeyPress::spaceKey)
                    && k.getModifiers().isCtrlDown() && k.getModifiers().isShiftDown())
                    ++chords;
                return false;
            }

            juce::Component::SafePointer<juce::Button> target;
            int chords = 0;
        } witness (*choice.replace);

        const auto transition = [&] (unsigned scan, bool down) {
            chordTransition (trace, input, window, scan, down);
        };

        waitForLaterTick (test, GetTickCount());
        const auto from = trace.count;
        const auto plain = input.send (window, spaceScan, true);
        // Keep the queue blocked until both *later* modifiers are physically
        // down. This is the exact bad asynchronous sample used by doKeyChar.
        input.send (window, ctrlScan, true);
        input.send (window, shiftScan, true);
        const auto deadline = juce::Time::getMillisecondCounterHiRes() + 1000.0;
        while ((GetAsyncKeyState (VK_CONTROL) & GetAsyncKeyState (VK_SHIFT) & 0x8000) == 0
               && juce::Time::getMillisecondCounterHiRes() < deadline)
            Sleep (1);

        test.require (test.pumpUntil ([&] { return witness.chords != 0; }),
                      "the queued Space reached the focused button with both later modifiers");
        const auto* delivered = trace.find (from, [&] (const auto& row) {
            const auto& e = row.event;
            return atPoint (e, "admit-enter") && e.originalMessage && tracedInput (e, plain)
                && e.targetWindow == window.hwnd() && e.focusedComponent == choice.replace.getComponent()
                && matchesInput (e, spaceScan, true);
        });
        test.require (delivered != nullptr && ! delivered->queuedChord && delivered->asyncChord
                      && delivered->event.flags == 0x00390001, "original plain Space preceded both asynchronous modifiers");
        unchanged();
        std::printf ("Replace queued plain Space: native=1 queued-chord=0 async-chord=1 deliveries=%d no-save=1\n",
                     witness.chords);
        // Holding the old Space as the modifiers arrive is still not a command.
        waitForLaterTick (test, GetTickCount());
        transition (spaceScan, true);
        unchanged();
        transition (spaceScan, false);
        waitForLaterTick (test, GetTickCount());
        transition (spaceScan, true);
        transition (spaceScan, false);
        transition (shiftScan, false);
        transition (ctrlScan, false);
    }
    else
    {
        waitForLaterTick (test, GetTickCount());
        const auto& fresh = injectAndObserve (trace, input, window, identity, true);
        (void) releaseLater (trace, input, window, identity, fresh);
    }

    save.verifySaved();
    test.require (choice.replace == nullptr && choice.cancel == nullptr && ! window.field->isShowing(),
                  "a distinct focused activation retired exactly this question");
}

void ordinaryOverlap (WindowsCustodyTrace& trace, TestInputStream& input, Window& window, unsigned opener)
{
    SaveWitness save (window, juce::String ("Windows ordinary overlap ") + physicalName (opener) + " z");
    const auto companion = opener == mainReturn ? keypadEnter : mainReturn;
    focusEditorShell (trace, window);
    (void) injectAndObserve (trace, input, window, opener, true);
    save.open();
    trace.test.require (trace.last().pending == heldBit (opener), "opening key was the only held confirmation");
    (void) injectAndObserve (trace, input, window, companion, true);
    const auto& repeat = injectAndObserve (trace, input, window, companion, true);
    trace.test.require ((static_cast<unsigned> (repeat.event.flags) & (1u << 30)) != 0 && trace.last().pending == 3u,
                        "ordinary overlapping keys and a real repeat retained both physical holds");
    save.requireNoSave();
    const auto& openerUp = releaseLater (trace, input, window, opener, repeat);
    trace.test.require (trace.last().pending == heldBit (companion), "releasing the opener preserved the physically held companion");
    save.requireNoSave();
    const auto& companionUp = releaseLater (trace, input, window, companion, openerUp);
    trace.test.require ((static_cast<unsigned> (companionUp.event.flags) & (1u << 30)) == 0,
                        "ordinary companion release carried a clear previous-down bit");
    std::printf ("Windows custody premise: ordinary-overlap previous-down=0 alias=%s\n", physicalName (opener));
    trace.test.require (trace.last().pending == 0, "ordinary release with previous-down clear retired its held identity");
    save.requireNoSave();
    save.finish (trace, input, opener);
}

void sameTickRearm (WindowsCustodyTrace& trace, TestInputStream& input, Window& window, unsigned identity)
{
    SaveWitness save (window, juce::String ("Windows same-tick rearm ") + physicalName (identity) + " z");
    focusEditorShell (trace, window);
    const auto& oldDown = injectAndObserve (trace, input, window, identity, true);
    save.open();
    const auto& tiedUp = injectAndObserve (trace, input, window, identity, false, nativeTime (oldDown));
    trace.test.require (nativeTime (tiedUp) == nativeTime (oldDown), "ordinary original release used the exact opening-down tick");
    std::printf ("Windows custody premise: same-tick-release alias=%s\n", physicalName (identity));
    trace.test.require (trace.last().pending == heldBit (identity), "same-tick ordinary release preserved the original hold");
    save.requireNoSave();

    waitForLaterTick (trace.test, nativeTime (tiedUp));
    const auto& nextDown = injectAndObserve (trace, input, window, identity, true);
    trace.test.require ((static_cast<unsigned> (nextDown.event.flags) & (1u << 30)) == 0,
                        "ordinary retry after the ambiguous release was physically fresh");
    save.requireNoSave();
    const auto& validUp = releaseLater (trace, input, window, identity, nextDown);
    trace.test.require (trace.last().pending == 0, "later original release discharged the unresolved hold");

    const auto& tiedDown = injectAndObserve (trace, input, window, identity, true, nativeTime (validUp));
    trace.test.require (nativeTime (tiedDown) == nativeTime (validUp)
                        && (static_cast<unsigned> (tiedDown.event.flags) & (1u << 30)) == 0,
                        "fresh ordinary rearm used the exact previously accepted release tick");
    std::printf ("Windows custody premise: same-tick-rearm alias=%s\n", physicalName (identity));
    trace.test.require (trace.last().pending == heldBit (identity), "same-tick fresh rearm established custody");
    save.requireNoSave();
    (void) releaseLater (trace, input, window, identity, tiedDown);
    trace.test.require (trace.last().pending == 0, "later proved physical release reopened confirmation eligibility");
    save.requireNoSave();
    save.finish (trace, input, identity);
}
