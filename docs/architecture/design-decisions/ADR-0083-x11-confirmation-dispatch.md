# ADR-0083 - Ordered X11 Save Preset confirmation

**Status:** Accepted X11 engineering scope under owner decision HD-12 (2026-12-06 UTC). The D261-DARWIN amendment below has owner-authorized implementation scope. PR #261 integrated the platform work at `77061b8bd63c1a658ae644bc991149db07ab3ba9`; named-host and release acceptance remain separate.

The original 9.0.6 pin below is historical. ADR-0084 records the later 9.0.7
upgrade and its rebased platform overlay identities.

## Context and problem

The pinned JUCE component receives a normalized Return press and a separate
boolean key-state notification. A live X11 keymap query cannot establish the
ordering or origin of those notifications. The queued physical re-press
fixture loses four genuine confirmations. A second X11 observer also sees
events ahead of the name editor's preceding text input.

## Options

Keep the conservative snapshot guard, submit from a secondary observer, or
classify confirmation events in the existing JUCE dispatch that delivers the
editor key. The first leaves the functional failure. The second would give a
different event queue ownership of the save transaction.

## Decision

Keep JUCE 9.0.6 upstream commit `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
Authorize a reproducibly applied X11-only extension for ordered Return and
keypad Enter metadata on the existing focused-component dispatch. An
unclassifiable native event cannot submit a preset. Preserve unrelated
components, the existing submission transaction and the host's connection
and repeat settings. No thread or input interception is introduced. This
narrowly amends the earlier restriction in HD-01. HD-02 and HD-03 retain
their fail-closed and private-test-display requirements.

## Consequences

Distinguish the upstream base from the patched effective dependency in
builds and evidence. Retain the physical and synthetic repeat controls, both
key identities, pre-dispatch text, focus and transaction checks. Remove the
extra production Xlib connection if ordered dispatch covers its role.

## Related code

`src/PluginEditor.cpp`, `tests/editor_return_key_tests.h` and
`worklogs/save-preset-return/SplitRepeat.cpp`.

## Evidence + confidence

The original native-peer fixtures verify the four missed physical presses
and establish the observer ordering limitation. The approved extension still
requires final-head review and verification in supported hosts.

## Effective Linux dependency

The local patch is `cmake/patches/juce-9.0.6-ordered-x11.patch`, SHA-256
`27434d3f6d8d0e3bc186d692dea1fabd2546ea9250b30699cb2ad63238639917`.
`cmake/PrepareJuceOverlay.cmake` archives the exact verified Git tree into the
build directory, applies the patch there and records both identities and
the complete inventory SHA-256
`60cef0112a59706f3115622fde54abd96aa29eb0559bdedcd7b5d3e604604b75`.
Reconfiguration verifies the complete prepared tree. The fetched
checkout remains pristine. The existing ADR-0071 provenance rejection
still follows dependency configuration and precedes product creation.
The effective directory ends in `juce-src` so the existing vendor-only
UBSan rule continues to cover the same dependency sources after preparation.
First-party instrumentation and the sanitizer ignorelist retain their scope.
An explicit Linux checkout at the pinned commit must be clean. The same
build-owned patch is applied to it. Commit intentional comparison edits on
an alternative revision to build those bytes directly. Under the original
X11-only decision, other platforms used their original source. Linux
comparisons without the native dispatch receipt cannot authorize keyboard
Save from an unclassified event.

The opt-in metadata is scoped to the original `KeyPress` object during
existing peer dispatch. The state distinguishes observed native keycodes
before JUCE normalizes the two Return keys. Held and overlapping presses,
XSendEvent events marked `send_event`, and unknown provenance cannot
confirm. A release and press at the same timestamp for one physical
keycode also cannot confirm. A later
separate release and press reaches the normal focused text editor and
Save transaction. Both keysyms may identify one physical key or several
distinct physical aliases. Native event state establishes which other
mapped keys were released. A held or indeterminate alias prevents
submission. The focused editor remains the submission owner. The patch
preserves repeat settings and the existing X11 connection ownership.

The [earlier review patch](https://github.com/skyRolly/Anamorph/blob/b0f44b7d24a0284c34ab646b0a4215907c95406e/cmake/patches/juce-9.0.6-ordered-x11.patch)
had SHA-256 `499005b2736623bfeddde6efab3186feb9c606eaf01cd168735397f425525d52`.
Its separate receipt identifies the earlier native replay.

The [HD-20 patch](https://github.com/skyRolly/Anamorph/blob/283f5783a5aaf13a25e33fd48279f48575651353/cmake/patches/juce-9.0.6-ordered-x11.patch)
had SHA-256 `58a72c28f96644358bccd10e852e2245f197e2bde1c8fd9f0dac3e23470549b7`.
Its build migration and native replay remain associated with that patch.

The [initial HD-28 and HD-29 patch](https://github.com/skyRolly/Anamorph/blob/304e87ef9d121cab1ee9eb293d0bbb00917bbdf4/cmake/patches/juce-9.0.6-ordered-x11.patch)
had SHA-256 `c32bc4903309451ff3df3d7451281046b104e8d6a0786009703889bcb6b11c15`.
Its complete-inventory receipt and peer evidence describe that effective source.

The [complete-inventory and physical-alias patch](https://github.com/skyRolly/Anamorph/blob/762ba1104ea80912952731fb349609bfce0193b4/cmake/patches/juce-9.0.6-ordered-x11.patch)
had SHA-256 `3fc0911a76cf94366a654b08bdf3f71228b004a1552fd85b75505273df19fc00`
and inventory `5ca109c6660add5456a4d6bf42c1a801e13a93a921111d131df41a905718770c`.

## Effective binary identity (owner decision HD-20, 2026-12-06 UTC)

Linux configurations that prepare the pinned patch give the prepared
`juce-src` and its `juce-build` sibling the same upstream and patch identity.
This applies to FetchContent and `ANAMORPH_JUCE_PATH`, including the nested
`juceaide` cache and generated helper tools. An existing unpatched build keeps
its original JUCE cache. Reconfiguration verifies the receipt again and
reuses the matching effective directory. An approved patch revision with a
different checksum receives a different source and binary pair.

To roll back, reconfigure the unpatched project revision with its original
dependency setting. Its original binary directory and nested cache remain
available. Explicit alternative-revision comparisons retain their original
binary directory. The original non-Linux behavior preceded D261-DARWIN.
Keep separately identified
receipts for comparisons between patched and unpatched binaries. Rolling
back the ordered event implementation restores its recorded keyboard
limitation.

## Complete source receipt and shared physical key (HD-28 and HD-29)

The upstream commit and approved patch define the complete effective
source. Every pinned Linux configuration compares the prepared tree
with a fresh expectation derived from that Git object and patch. The
archive repository uses the pinned object database with isolated export
attributes and Git configuration. Local checkout export settings do not
select the effective source contents. The receipt includes the complete source-inventory digest. Reuse requires
matching contents, inventory, file types and symlink targets. An altered
prepared directory is reported before JUCE configuration and is left
in place for inspection. The identity-specific source and tool-cache
layout remains in effect. This check covers effective source integrity
against accidental or unauthorized changes to a retained copy.

If both confirmation keysyms resolve to the same physical keycode, the
ordered classifier uses one confirmation identity. A genuine release
and a separate press may confirm through the original focused key event.
Repeat, events marked `send_event` and indeterminate events retain the
existing fail-closed behavior. The private XTest fixture generates
server-dispatched transitions, so it exercises the fresh release-and-press
route independently of the XSendEvent rejection control.

## Event-ordered mapping and isolated Git object format (HD-38 and HD-39)

JUCE observes keyboard map notifications in its existing native dispatch
order. Its confirmation classifier uses an XKB map on that connection and
validates the original keycode, event modifiers and native symbol against
that map. A request fence defines the first serial the snapshot covers.
Queued events that predate the fence cannot use a snapshot acquired after
them. Each genuine mapping notification invalidates the previous snapshot.
Unavailable mapping evidence leaves confirmation indeterminate. The
focused KeyPress callback still owns submission and text order. A new map
for the same core keyboard and keycode range retains observed physical
transitions. A keyboard identity or keycode range change clears them.

The isolated Git archive repository always initializes as SHA-1 and clears
the inherited object-format preference. Its verified upstream object
database, prepared-source inventory and identity-specific cache are unchanged.

The preparation step binds patch application to the archive Git directory
and its staging work tree. It hashes and applies one build-owned patch copy
and verifies the marker before hashing the complete inventory. Repository
queries ignore inherited Git routing from a calling hook or worktree.
Inventory enumeration treats the build path literally,
including square brackets. A checkout identity probe that fails, times out
or produces an incomplete result stops configuration. Verified alternative
revisions and explicit source archives retain their unpatched comparison paths.

## D261-DARWIN amendment (2026-12-10 UTC)

On the pinned macOS peer, JUCE maps keypad Enter to Return before changing
its logical keys-down list. Releasing one physical key can clear that list's
shared Return entry even while the other key is repeating. The Save editor's
old focus and release guard could then admit that repeat. This is a source
finding. Native overlap and host behavior require the tests below.

The owner approved a separate Darwin overlay on the same JUCE commit.
Approval provenance is owner-authorized AI technical review by ChatGPT.
The original scope request and IME addendum retain their historical status.
[Original request and addendum](https://github.com/skyRolly/Anamorph/pull/261#issuecomment-7526534598)

The existing AppKit peer reads the original physical key code and repeat
metadata. It expects the SDK codes of 0x24 for main Return and 0x4c for
keypad Enter. The production check requires matching native event type,
key code and down-repeat evidence, HID system source state, and zero
source process ID. Physical input in the target hosts must verify these
fields. The peer records observed pending releases for both keys
independently, including transitions delivered before the Save name field
gains focus. A fresh other-key down under an outstanding barrier joins it.
Only the corresponding observed native key-up clears that key. Focus loss,
command-generated release, and an unproved event cannot clear it. If a
release went to another application, a new observed press and release of
the pending key can re-establish custody. A later fresh key gets one chance
to confirm through the focused field.

The classification belongs to the original focused KeyPress and its native
dispatch. Per-key timestamp ordering protects release custody. A shared
ordering fence denies offers from stale or redispatched events. This is
observed dispatch custody. A hold entirely outside that dispatch is not
recorded as a witnessed press or release. The fresh offer is single-use
across the IME selector and fallback, key
equivalent forwarding, and nested dispatch. The opening event, a repeat,
and an event without the peer's provenance cannot submit a preset. The
TextEditor Return callback, posted button click, and existing Save attempt
and completion still own submission. Mouse Save and Escape stay available
in an unpatched comparison build. Windows retains the existing guard.

Both Darwin dependency entry points prepare their own effective source
and binary roots. The canonical inventory and the nested juceaide build
share the pinned-base and patch identity. The Linux patch and its receipts
retain their recorded scope.

The Darwin patch is `cmake/patches/juce-9.0.6-darwin-ordered-confirmation.patch`,
SHA-256 `baf2e1f2a30872083d329bc3634d9dd84d842bb972e48934695328bcb62cc3a4`.
The canonical prepared inventory is
`e106e4d1290ad455a97a5c9cdde1594006388b8809c82371416af7ee9638db02`.
The effective source and binary directories are `juce-src` and `juce-build`
under `juce-darwin-<upstream-commit>-<patch-sha256>`. This preserves the
vendor source classification used by the sanitizer rules. The source-only
receipt establishes the inventory independently of native execution.

The AppKit peer regression uses test-owned windows and preset storage.
Constructed-event rejection and controlled native dispatch replay have
separate evidence from physical input in an AU or VST3 host. The native
checklist retains the key-code, overlap, host focus, and binary-identity
requirements. [Native test procedure](../../procedures/TESTING.md#editor-return-and-keypad-enter)

## Ordered Return follow-up (2026-12-12 UTC)

The maintainer delegated the bounded implementation decisions to
owner-authorized AI technical review by ChatGPT. The existing qualification
and native acceptance gates still apply. This review authorizes the
same-window Darwin receiver routing, X11 sent-event custody correction,
bounded Windows release evidence, and directly related validation fixes.

On Darwin, AppKit can ask an unrelated JUCE peer to handle a Return key
equivalent before asking the first-responder peer in the same window.
JUCE's logical dispatch can reach the globally focused Save field from
that unrelated peer. The field's fail-closed response would stop native
traversal. The unrelated peer returns unhandled when the other JUCE peer
owns the native first responder and actual focused target in the same
window, with its existing modal eligibility. The actual receiver keeps
its per-key opening barrier and single-use original dispatch offer. The
same-window fixture uses one event object and honors the first peer's
Boolean result before forwarding it to the receiver.

On X11, JUCE's repeat filter keeps its ordinary type, keycode and timestamp
rules. The ordered confirmation tracker requires the adjacent matching
press to be server-dispatched before treating the release as repeat.
Sent events provide neither Save permission nor physical custody. The
mapping request fence and comparisons for shared and separate aliases
remain in effect. Native-child focus continuity is deferred pending a
witness for a genuine delivery route back to the parent peer. A focus
transition alone cannot grant release custody.

The earlier Windows overlay recorded physical scan and extended Return
identity at native WndProc and host-offer admission. The host path records
the release before translation or a queued character can trigger an early
return. The original admitted press can grant one scoped KeyPress
opportunity to the opted-in focused Save field. Translated characters and
reentrant dispatch retain ordinary routing without inheriting that
opportunity. The initial virtual-key sample may establish startup
uncertainty. Per-key ordered observations own release and rearming. The
existing TextEditor callback and posted Save transaction retain ownership.
Ordinary Win32 messages support this bounded queue and receiver model.
Physical input and actual host hooks require separate acceptance.

The base remains JUCE 9.0.6 at `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
Each effective source inventory is regenerated independently from that
pin and the verified platform patch. Its nested binary directory must
import and hash the exact canonical `Custom` juceaide executable. Windows
uses `juce-windows-<sha256>`, where the digest covers the full upstream
commit and patch hash separated by a colon. This keeps the Visual Studio
helper's tracking paths short. The receipt still stores both full source
identities and the inventory. Earlier patch hashes and inventory receipts
above retain their original scope.

| Effective platform | Patch SHA-256 | Canonical source inventory SHA-256 |
| --- | --- | --- |
| Linux X11 | `7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d` | `e387d5ad015bca6268cd1c3f65540d703e67e5cb5c7ba4ba85e4def7b8feee07` |
| Darwin | `e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015` | `ae4884be291804ab7bd4b6ba511272795f21493e041fa15b1328173ec103e418` |
| Windows (earlier overlay) | `66ea2d8f7a411514a59dc128c9f0a06bf7cc3a9ac8a987e976f75b6a543e7a45` | `dd7910dc87c71de753153719c2241aa1e2d3cef619e82d027083221fa0a6bccd` |

## Windows original queue admission follow-up - 2026-12-12 UTC

The maintainer authorized this bounded Windows UI correction. The earlier
in-focus guard could miss a corresponding release already queued to the
former focus HWND. A raw WndProc entry, a later asynchronous key sample
and a focus transition cannot establish which original press that
release belongs to.

The existing VST3 `WH_GETMESSAGE` hook observes the original keyboard
message on actual removal. Generic host dispatch retains its exact
`PM_REMOVE` predicate. A removal with additional observed flags can
update custody. Only an eligible original fresh Return down can use the
focused confirmation route at that boundary. Unrelated keys, releases,
repeats and ineligible downs keep their existing host routing. A peek
without removal establishes no custody.

The known JUCE pump also observes its original `GetMessage` result before
translation and dispatch. A bounded thread-local claim prevents that
pump from counting the same retrieval again when the existing hook
already observed relevant admission. A matching WndProc entry can consume
the one scoped offer for that original message. Ordinary routing stays
available to a raw WndProc call. A bare sent release or Return cannot
change custody or obtain a confirmation offer. Translated characters and
nested or forwarded dispatch do not inherit the offer.

The accepted queue observation requires `IMDT_KEYBOARD` and reported
`IMO_HARDWARE` or `IMO_INJECTED`. Unknown and system-origin reports
cannot establish custody or offer Save. The origin describes the
observed input and cannot separately establish a physical keyboard or
unique event identity.
[Reported Win32 input origins](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ne-winuser-input_message_origin_id)

Custody remains separate for main Return and keypad Enter. An admitted
down, including repeat, advances that key's ordering boundary. A witnessed
release at the eligible focused peer can retire only the matching hold,
and its original queue record must be strictly later than that key's
boundary. This includes a release that Windows retargets to the new
focused JUCE peer. An unproved release still addressed to the former
peer stays closed. A fresh offer also has to follow the dialog opening
and admitted observations of both identities. Focus transfer alone
cannot retire a hold.

The comparison uses recent native message time as coarse chronology.
It binds a nonzero timestamp at most 5000 ms old to the observation
clock's current DWORD era. It rejects future times and a backward
observation clock. An equal-tick up cannot retire custody. An equal-tick
or time-ineligible down can record a hold but cannot offer Save. At
wrap the comparison does not reconstruct a previous-era timestamp.
Valid later current-era input can rearm the matching key.

The chronology comparison assumes the producer supplies comparable
original message times within the admitted window. A Win32 input
injection caller can set `KEYBDINPUT.time`. Reported origin and original
queue scope establish the observed route. The comparison cannot
authenticate a deliberately chosen chronology.
[Windows keyboard input timestamp](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-keybdinput)

Save still requires one fresh offer consumed at the original focused
editor. The TextEditor callback, posted button click and preset attempt
retain submission ownership. The scoped addition leaves ordinary input,
mouse Save and Escape on their existing paths. Native replay, the
installed host route and physical keyboard acceptance retain separate
evidence.

The prepared Windows queue-admission source has patch SHA-256
`7ef9dfe7978b2d633d6b0a212441c1ac9771c7f1a96330a89ccdbf5af48b7e43`
and canonical inventory SHA-256
`1eaf3d6ac3a7fc4b77933d242dff5d11c70f353bd8d7a020bc01c34356075b9e`
on the same immutable JUCE commit.
[Windows source overlay](../../../cmake/patches/juce-9.0.6-windows-ordered-confirmation.patch)

## JUCE 9.0.7 overlay base - 2026-12-13 UTC

The owner approved the 9.0.7 implementation scope under ADR-0084. The earlier
9.0.6 patch and inventory receipts remain historical. The new base is
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` and the prepared identities are:

| Platform | Patch SHA-256 | Complete inventory SHA-256 |
| --- | --- | --- |
| X11 | `7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d` | `2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6` |
| Darwin | `e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015` | `dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab` |
| Windows | `ec7e88c3a70bebe5fb01976de53aed407f622d25f6a8cb46a6c58bf4d7fb4c58` | `aab117268aa3f3176cbabdcac5cf6f1bc81dbcc5b0cc732ef707b3bab0ffacf2` |

The X11 and Darwin patch bytes are unchanged. The Windows patch has rebased
hunk coordinates because the upstream peer changed before several zero-context
insertions. A clean application of the old patch can silently misplace those
insertions. `tests/verify_juce_overlay_rebase.py` verifies the applied-source
relationship and contains a stale-patch negative control. This source proof
is not native, physical-keyboard or named-host acceptance.

## Windows replacement choices - 2027-01-01 UTC

The owner approved the focused choice extension in
[ADR-0085](ADR-0085-user-preset-replacement.md). Only a live choice can
use the new Space offer. The original WM_KEYDOWN must follow the choice
boundary and carry a fresh physical Space with Ctrl and Shift in the
removing thread's keyboard state. Check before translation or re-entry.
A later async sample, repeat or WM_CHAR cannot supply this proof. Space
does not release a Return hold. A plain Return on a choice still requires
the existing ordered native offer. Keep host routing, the original hook
and the JUCE pump. This adds no global keyboard listener.

The prior Windows row above identifies ADR-0084's rebase. On the same
9.0.7 pin, the initial Windows choice patch SHA-256 was
`c06ae73bae04b66ff469fe4b989e4df11367d7b290f9be42257853e063307710`
and its complete prepared inventory SHA-256 is
`ade0f19b77d6a45b9a065c896887ea17fd1bae46f0d266dc8c1bcefe48e8df1b`.
The rebase verifier pins the four changed file pairs and still rejects
the stale patch. Those three receipts are historical after the change below.

## Held Space at the replacement prompt - 2027-01-01 UTC

The opening Ctrl+Shift+Space shortcut can outlive the Save button's
focus. Releasing modifiers alone does not release Space. For a keyboard
choice require the original ordered evidence for Space, Return and keypad
Enter. A press during a hold must itself be released. Only a distinct fresh
command can act. Keep the Save field's Return rule, mouse clicks and
accessibility presses independent (ADR-0085).

- X11 uses the existing fenced keymap, physical aliases, genuine releases
  and repeat checks. A constructed key cannot supply the choice.
- Darwin tracks physical Space separately for the choice in the native
  dispatch scope. Modifier changes are not a Space release.
- Windows captures Space up as well as down at original removal, including
  before the question opens. The ordering rule applies even to a repeat.
  A forwarded message or asynchronous key sample cannot clear the hold.

The same pinned JUCE 9.0.7 checkout supplies all three overlays. The
[rebase verifier](../../../tests/verify_juce_overlay_rebase.py) checks
the changed pairs. Complete prepared inventories are verified separately.

| Platform | Patch SHA-256 | Prepared inventory SHA-256 |
| --- | --- | --- |
| X11 | `eb4c35a14a20674b27641d2f604d73529f35722e4d9a3bb46f07cd44dd8909a3` | `90205580ce3d4f28808c30f027e9ad0c869fc0512dcfeb04e515ba0382ad930d` |
| Darwin | `8ba2ee6a06a686c200512c158cedee7590dc6f5d0e4be8ebb65d15d6f85cba9d` | `eeec49c4b82076aa07fb9d8214926986109d2f62994eab515364bcc80a04fd7d` |
| Windows | `a168b24f87d569b32ca67aa4226819a43ef772debb3bf6f21fe90ab721b3d8c5` | `54c76c5eff79c1814993aa48cbaf9cb33aa691fac07cb4357690b58a36324e1d` |
