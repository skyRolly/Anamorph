#pragma once

#include <juce_audio_processors/juce_audio_processors.h>
#include <cstdint>
#include <functional>
#include <memory>
#include "PluginParameters.h"
#include "StateCommandGate.h"   // anamorph::StateCommandGate (ADR-0036 section 31)
#include "XmlBoundary.h"        // anamorph::xmlBoundary (ADR-0055 / ADR-0056: the shared limits)

namespace anamorph
{

// ============================================================================
//  PresetManager  (F2)
//
//  FabFilter-style preset switching for the top bar: a flat list of FACTORY
//  presets (built in, defined as overrides on the default sound) followed by
//  USER presets (XML files in the local preset folder). Loading and saving only
//  ever touch the SOUND parameters -- the shared view/Settings params
//  (pid::viewParams) are never part of a preset, exactly like A/B and undo.
//
//  A preset load arrives as plain setValueNotifyingHost calls that open NO
//  gesture, so the processor's gesture-gated undo coalescer (ADR-0008) would
//  otherwise fold it into the baseline WITHOUT an undo step. The onAboutToLoad /
//  onLoaded hooks let the processor bracket each load and record the switch as a
//  single undoable step -- a preset change is a discrete, undoable user action.
// ============================================================================
class PresetManager
{
public:
    explicit PresetManager (juce::AudioProcessorValueTreeState&);

    struct Entry
    {
        juce::String name;
        bool         isFactory = false;
        juce::File   file;      // user presets only
        juce::String factoryId; // factory presets only -- immutable internal identity (#4)
    };

    // What PRODUCED the current sound, as opposed to what it is CALLED.
    //
    // The list used to be searched by NAME, so a user preset saved under a factory
    // preset's name could never be the "current" entry: the name matched the factory
    // row first and the drop-down tick stayed there no matter which of the two was
    // actually loaded. Identity therefore no longer travels as a name: a factory
    // preset is its immutable `factoryId` (the menu still SHOWS the name, and Save
    // Preset still pre-fills the name), and a user preset is its file on disk. The
    // two namespaces cannot collide, so a duplicate name is now merely a duplicate
    // label.
    //
    // It rides along with a state set through A/B and undo (both in-memory), and since
    // 0.9.2 it is ALSO persisted with the session so the indicator survives reopening a
    // project (ADR-0024 amendment). What is persisted is three additive strings in the
    // PLUG-IN state only -- user preset FILES keep their format byte-for-byte, and the
    // parameter state restores independently of whether the identity resolves.
    struct Selection
    {
        enum class Kind { unknown, factory, userFile };
        Kind         kind = Kind::unknown;
        juce::String factoryId;  // kind == factory
        juce::File   file;       // kind == userFile

        // "Is this the same row?" -- only the fields the kind actually uses take part, so a
        // stale factoryId left on a userFile selection cannot make two equal rows compare
        // different. Used to decide whether a preset load MOVED the identity (#4).
        bool operator== (const Selection& o) const noexcept
        {
            if (kind != o.kind) return false;
            switch (kind)
            {
                case Kind::factory:  return factoryId == o.factoryId;
                case Kind::userFile: return file.getFullPathName() == o.file.getFullPathName();
                case Kind::unknown:
                default:             return true;
            }
        }
        bool operator!= (const Selection& o) const noexcept { return ! operator== (o); }
    };

    // The wire form of a Selection: three plain strings, so the encoding lives with the
    // type rather than being spelled out at each serialization site.
    //
    // A user preset sitting DIRECTLY in the preset folder is stored as its FILE NAME, not
    // its full path: there the name is already a complete identity (`refresh()` scans the
    // folder non-recursively, so only direct children can ever be menu rows), it keeps the
    // user's home directory out of the saved project, and a project moved to another
    // machine still resolves. Anything else stores its absolute path, which keeps
    // `decode(encode(s)) == s` true: a file loaded from outside the folder, one nested in a
    // sub-folder of it (whose bare name would decode to a DIFFERENT same-named file sitting
    // directly in the folder), and one whose name juce::File::isAbsolutePath would accept --
    // a leading `~` on POSIX -- which would decode to a literal relative path instead.
    struct SelectionFields { juce::String kind, factoryId, userFile; };
    static SelectionFields encodeSelection (const Selection&);
    static Selection       decodeSelection (const juce::String& kind,
                                            const juce::String& factoryId,
                                            const juce::String& userFile);

    // Local user-preset folder (created on demand; OS/JUCE application-data root):
    //   macOS  ~/Library/RollyTech/Anamorph/Presets
    //   Win    CSIDL_APPDATA/RollyTech/Anamorph/Presets (typically %APPDATA%)
    //   Linux  ~/.config/RollyTech/Anamorph/Presets (default; may be redirected)
    static juce::File presetDirectory();
    static juce::String fileSuffix() { return ".anamorph"; } // shared with the OS chooser filter (#3)

    // ADR-0055 (0.9.9). THE TWO BOUNDARIES A PRESET FILE MUST BE INSIDE BEFORE IT IS PARSED, and
    // both are measured rather than guessed: a preset this plug-in writes is **1525 bytes** at 36
    // `PARAM` nodes and is nested exactly **two** deep (root + PARAM). The caps are 172x and 4x
    // those, which leaves a future parameter set every room it could want while still refusing the
    // 21 KB file that crashed the parser on a 1 MB stack and the unbounded read that tracked file
    // size to 264 MB. They live here, not in the .cpp, so the regression can name the same
    // constants the loader enforces instead of repeating the literals beside it.
    //
    // ADR-0056 (0.9.9) adopted these SAME two numbers for the host session chunk and for each A/B
    // slot payload, so the literals moved to `XmlBoundary.h` and these two names now point at
    // them. Two copies of "256 KB" are two things that can disagree; the values are unchanged.
    static constexpr juce::int64 maxPresetBytes = anamorph::xmlBoundary::maxDocumentBytes;
    static constexpr int         maxPresetDepth = anamorph::xmlBoundary::maxDocumentDepth;

    // The label a manager carries before any session, preset load or save -- and therefore also
    // the right answer for a session that predates the `presetName` field (< 0.6). It is a
    // CONSTANT on purpose: the restore path needs a fallback for that case, and the obvious
    // candidate -- currentName() -- is whatever the PREVIOUS project left on this instance,
    // since hosts reuse one processor across setStateInformation calls.
    static juce::String defaultName() { return "Default"; }

    void refresh();                                  // rescan the user folder
    const juce::Array<Entry>& entries() const noexcept { return list; }

    juce::String currentName() const noexcept { return current; }
    int  currentIndex() const noexcept;              // -1 when name not in list
    bool isDirty() const;                            // sound edited since load/save

    // (Selection also travels with the SESSION since 0.9.2 -- see encodeSelection below.)
    // The preset "metadata" that must travel WITH a state set through undo / A-B /
    // copy (#6): the base preset name and the clean-signature it was loaded at.
    // isDirty() = (current sound != baseline), so restoring both reproduces the
    // name and compares the restored sound with that reference. A successful
    // write refreshes the reference for the same user path in this instance.
    juce::String baseline() const noexcept { return sigAtLoad; }
    const Selection& selection() const noexcept { return sel; }
    // `sourceSel` carries the identity (#4) so an A/B switch, an undo or a session restore
    // puts the tick back on the row that actually produced the sound. A pre-0.9.2 session
    // has none to carry, and passes the default (unknown) -> the name fallback.
    //
    // `baselineSig` IS THE BASELINE, VERBATIM (ADR-0037). Every producer decides it from bytes
    // before it gets here: the constructor, load / loadFile (§18), saveUser (§17), and therefore
    // currentStateSet and every undo / redo / A-B / copy snapshot built from it; adoptRestoreTail
    // through baselineOfRestore (§22); and, since ADR-0037, decodeRestore's readSlot for a slot
    // that recorded none -- a pre-0.6.4 A/B slot, which stored parameters alone. That last case
    // used to arrive EMPTY and was resolved here by reading the LIVE parameters -- correct only
    // because applyStateSet had applied them in the statement before, and wrong for any
    // audio-thread automation write landing between the two, which the read absorbed into the
    // clean baseline. It was the last live-read baseline in the model after rounds 9, 10 and 15
    // removed the other three. An empty baseline is now a caller error rather than a request:
    // asserted, and stored as given, where it reads as permanently modified -- loud where the
    // live read was silent. "No baseline recorded" is still not "modified"; it is decided at the
    // decode boundary, from the sound the bytes install, exactly as the root's is.
    //
    // There is deliberately NO identity-less overload. One existed until 0.9.2 and it made
    // "forget which row produced this sound" -- the mis-tick ADR-0024 exists to remove -- something
    // a caller could do without writing it down. Pass `Selection()` explicitly to mean it.
    void setMeta (const juce::String& name, const juce::String& baselineSig,
                  const Selection& sourceSel)
    {
        jassert (baselineSig.isNotEmpty());   // ADR-0037: derived by the producer, never read live here
        current = name;
        sigAtLoad = baselineSig;
        sel = sourceSel;
        if (onMetaChanged) onMetaChanged ({ MetaChange::adopted });
    }

    // The sound signature of an APVTS's parameters, as a pure function of the
    // parameter values (each an atomic read), so any thread can compute it without
    // touching this manager: an off-message-thread restore needs it for the
    // "restored state counts as its own clean baseline" fallback (D-2). soundSig()
    // is exactly this over the manager's own APVTS.
    static juce::String soundSignatureFor (const juce::AudioProcessorValueTreeState&);

    // The signature of the LIVE state `savedSound` was just captured FROM -- the clean
    // baseline of a preset saveUser has just written (D-2 round 9, ADR-0036 §17). Derived
    // from the tree alone, so it describes the BYTES rather than a second read of the live
    // parameters, and it equals `soundSignatureFor` of that live state bit for bit: the
    // tree holds the denormalised value, so resolving it back IS the one rendering pass
    // the live side applies. It resolves every parameter through the same rule the loader
    // applies, so a file cannot mean one thing to the apply path and another here; State
    // test 52 pins the equality by measurement over the whole parameter set. It is NOT the
    // signature the parameters will report after that tree is LOADED -- that is one
    // store/report pass deeper and is soundSignatureAfterLoading's job (§18).
    static juce::String soundSignatureForSavedTree (const juce::AudioProcessorValueTreeState&,
                                                    const juce::ValueTree& savedSound);

    // The signature `soundSignatureFor` will return once `savedSound` has been LOADED
    // through applySoundTree -- the clean baseline of a preset the plug-in has just
    // loaded (D-2 round 10, ADR-0036 §18, closing KI-029). Derived from the tree alone,
    // like the save-side one, so no live read and no window for automation to land in.
    //
    // WHY IT IS NOT soundSignatureForSavedTree. A save's baseline describes live state
    // the tree was captured FROM; a load's describes live state that was written from the
    // tree and then read back through the parameter's own store/report pair. That pair
    // is one range mapping deeper -- setValue stores convertFrom0to1(x), getValue reports
    // convertTo0to1 of it -- and for the four frequency ranges built from custom log/exp
    // lambdas that extra pass is not idempotent in float. Modelling it here is what makes
    // the post-load live signature equal this one BIT FOR BIT for every parameter kind:
    // the same arithmetic on the same inputs. Measured in round 11 over 20000 values x 33
    // parameters and 3000 full save/XML/load round trips, in BOTH the Release and the
    // ThreadSanitizer build, with no exceptions -- so there is no tolerance anywhere on this
    // path.
    //
    // Round 10 briefly reconciled this against a live read-back within 1e-6, believing the
    // equality toolchain-dependent, and that window absorbed real automation writes into the
    // baseline (ADR-0036 §19). Its stated mechanism -- FMA contraction differing between the
    // two chains -- cannot have applied in the build where the equality failed, which
    // ADR-0031 compiles with `-ffp-contract=off` at 0 FMA instructions emitted. What round
    // 11 does NOT claim is the cause of that red run: a fixed shared probe path reproduces
    // the same kind of mismatch on demand, but round 10's own reproduction did not fail this
    // test. The equality is asserted because it is the product invariant -- a just-loaded
    // preset must read clean -- so a toolchain that broke it would be reporting a real defect
    // on that toolchain, to be fixed by making the two sides agree, never by widening the
    // comparison.
    //
    // State test 55 measures the equality and shows the save-side signature would NOT do here
    // (2 in 3000), which is why the two exist; State test 57 pins the boundary behaviour.
    static juce::String soundSignatureAfterLoading (const juce::AudioProcessorValueTreeState&,
                                                    const juce::ValueTree& savedSound);

    // The same prediction for a SESSION-SHAPED tree -- the APVTS child of a project, an A/B
    // slot, an undo step -- which may carry `raw` as well as `value` and is applied through
    // replaceState + reassertParameters rather than through applySoundTree (ADR-0037). Its
    // resolver is `anamorph::sessionNormalisedValue`, the one function that path asserts from
    // and the text repair writes from, so the post-apply live signature equals this by the same
    // arithmetic on the same inputs -- the property soundSignatureAfterLoading has for presets
    // since round 11. A preset is APPLIED through `value` alone -- `normalisedFromSavedTree` reads
    // no other attribute -- while a session prefers `raw`, and that difference is why two
    // predictors exist and not one.
    //
    // CORRECTED IN 0.9.9 (ADR-0055). This sentence used to read "a preset file never carries
    // `raw`", which is false: a preset saved after an undo, a redo or an A/B apply does carry it,
    // because those install a state-set tree bearing `raw` through `replaceState` and `saveUser`'s
    // `apvts.copyState()` then writes the live tree as it stands. Measured while building the
    // round-43 preset boundary, which refused files this plug-in had written until the attribute
    // was admitted. What the file CARRIES and what the preset path READS are different questions;
    // only the second one decides which predictor applies, and that half was always right.
    //
    // Used by decodeRestore for the root's `restoredSoundSig` (§22) and for a slot that recorded
    // no baseline.
    static juce::String soundSignatureAfterRestoring (const juce::AudioProcessorValueTreeState&,
                                                      const juce::ValueTree& sessionSound);

    // ADR-0036 ROUND 27 (Devin R640). QUEUED IS NOT DONE.
    //
    // THE DEFECT, in one line: round 25 made a save and a chooser-load DEFERRABLE (they replace
    // state, so they may not run inside a multi-store user transaction) and returned `true` when
    // the work was merely queued, on the reasoning that "reporting failure would make the editor
    // say the file could not be read when it simply has not been read YET". The editor's
    // `if (saveUser (...)) { showSavePreset (false); ... }` therefore closed the Save dialog on a
    // save that had not happened, the deferred call discarded its own result (`(void) saveUser`),
    // and an I/O failure -- a read-only preset folder, a full disk -- reached nobody at all.
    //
    // THE OWNER-APPROVED CONTRACT, implemented below. A synchronous result means the operation
    // really completed; anything that cannot complete synchronously reports its FINAL result
    // through an explicit completion, and the initiating UI stays pending until it arrives.
    //
    //   `onComplete`, when supplied, is called EXACTLY ONCE with the final success/failure --
    //   synchronously, before this returns, for `completed` and `failed`; later, from the
    //   deferred execution, for `deferred`. A caller can therefore ignore the return value
    //   entirely and still be correct, which is what the editor does.
    //
    // WHY THE RETURN TYPE CHANGED RATHER THAN THE MEANING OF `true`. A scoped enum makes every
    // caller a compile error, so no reader can carry the old reading forward by accident; it has
    // no implicit conversion to bool, so `if (saveUser (n))` cannot compile and quietly mean
    // "queued OR saved" again. That is the whole reason it is not a bool with a new comment.
    enum class OpResult
    {
        failed,      // decided NOW, and it did not happen: the name is illegal, the file unparsable
        completed,   // decided NOW, and it happened
        deferred     // queued behind an open user transaction; `onComplete` reports the real answer
    };

    // ROUND 43 (0.9.9, ADR-0055). EVERY LOADER REPORTS NOW; ONLY ONE OF THEM DID BEFORE.
    //
    // `loadFile` has carried R640's completion contract since round 27. The two LIST loaders were
    // `void`, so a row whose file is not a readable preset was a silent no-op: nothing reached the
    // editor, and because `step` is RELATIVE and a failed load leaves `current` where it was, the
    // next press re-derived the same unreadable row -- measured on `0e32e65`, four presses of Next
    // and four times the same row, with every preset beyond it unreachable. The contract is R640's
    // unchanged and merely extended to the other two doors: a synchronous result means the thing
    // really happened, and `onComplete`, when supplied, is called EXACTLY ONCE with the final
    // answer -- synchronously for `completed` and `failed`, later for `deferred`.
    OpResult load (int index, std::function<void (bool)> onComplete = {});   // message thread only
    // An absolute pick identifies the row the user actually saw. A menu can
    // outlive a refresh, just as a queued load can outlive its list index.
    OpResult loadEntry (Entry, std::function<void (bool)> onComplete = {});
    // `load` with the drain already done. `step` calls this directly: it has drained itself and
    // derived its row from what that drain established, and a second adoption here would move
    // the selection under a row already chosen (ADR-0036 §23, round 16).
    OpResult loadAdopted (int index, std::function<void (bool)> onComplete = {});
    // ...and with the row's preset ALREADY PARSED (0.9.9). `step` reads a candidate row to decide
    // whether to skip it; carrying that tree into the load is what makes the decision and the load
    // describe the SAME bytes. See the private overload below.
    // Load an arbitrary .anamorph file (OS chooser, #3). The PARSE is synchronous even when the
    // apply is deferred (§9): "this is not an Anamorph preset" is knowable now, so it is answered
    // now, and the deferred half then cannot fail.
    OpResult loadFile (const juce::File&, std::function<void (bool)> onComplete = {});
    // Prev/next with wrap-around -- and, since 0.9.9, PAST a row that will not load. A relative
    // request asks for "the one after this", so an unreadable row is something to step over rather
    // than a wall to stop at; the pass is bounded by the list length, and if nothing in the list
    // loads the answer is `failed` and the current preset is untouched. An ABSOLUTE request keeps
    // the opposite rule: `load(index)` reports and stays, because the user named THAT row.
    OpResult step (int delta, std::function<void (bool)> onComplete = {});
    // ADR-0085. Only an explicit choice in the current dialog can submit
    // an occupied destination. Keep the same immutable expectation on retry.
    struct SaveTarget;
    using SavePlan = std::shared_ptr<const SaveTarget>;
    enum class SaveResult { saved, failed, changed, unavailable };
    using SaveCompletion = std::function<void (SaveResult)>;
    static SavePlan inspectSave (const juce::String& name);
    static bool needsReplacement (const SavePlan&);
    OpResult saveUser (SavePlan, SaveCompletion);

   #if defined (ANAMORPH_FIXTURE_DIR)
    // Backend fixtures issue a deliberate write, including known overwrites.
    // The product has no raw-name submission path.
    OpResult saveUser (const juce::String& name, std::function<void (bool)> onComplete = {})
    {
        return saveUser (inspectSave (name), [onComplete] (SaveResult r)
        {
            if (onComplete) onComplete (r == SaveResult::saved);
        });
    }
   #endif

    // REMOVED in D-2 round 15 (ADR-0036 §22): `adoptRestoredState (name, sel)`, the host-restore
    // entry point for a session that carried no `presetBaseline`. It derived the baseline from a
    // LIVE read of the parameters at the moment it was called -- which for a host thread's restore
    // is an unbounded window after the restore itself -- so every sound edit made in that window
    // was absorbed into the clean baseline and the indicator reported the user's own edits as
    // clean. The caller now resolves that baseline from the restore's own bytes, at decode time
    // (`AnamorphAudioProcessor::baselineOfRestore`), and adopts it through `setMeta` like every
    // other restore. The entry point is gone rather than fixed so the live-read rule cannot come
    // back through it: the only side that can name a restore's own sound is the side holding the
    // restore.

    // Undo bracketing (set by the processor). onAboutToLoad fires BEFORE any parameter changes
    // (flush a settled edit into its own step); onLoaded fires AFTER the new name/baseline are set
    // (record ONE undo step for the switch). Only load()/loadFile() fire them -- never session
    // restore, saveUser, or construction. Empty when no processor is bracketing (safe to skip).
    std::function<std::uint32_t()> onAboutToLoad;
    std::function<void()> onLoaded;
    // A LOAD IS A BULK SWAP (ADR-0057). onAboutToLoad raises the engine's forced duck with the swap's
    // sequence; onSoundApplied fires right after the load's LAST parameter store, and the processor
    // publishes the swap's completion there. The manager fires it EXACTLY ONCE for every
    // onAboutToLoad, on every exit path an exception included (SoundAppliedGuard), extending the
    // pairing rule above: a completion never missing, so the audio thread never waits for one.
    std::function<void (bool)> onSoundApplied;        // false when unwound before the last store
    // Separate authority boundary after metadata and caller completion callbacks.
    // Receives the visit issued by this load (zero if none) and whether it settled.
    std::function<void (std::uint32_t, bool)> onLoadFinished;

    // ADR-0008, ROUND 25 (Devin R1279-1283). A LOAD, A STEP AND A SAVE ARE STATE-REPLACING USER
    // COMMANDS, and one of them arriving from inside a multi-store user transaction is the same
    // defect Undo has. The host pumps its message loop from a parameter dispatch, the preset
    // buttons' `onClick` runs on the message thread, and a load then replaces the sound underneath
    // a half-applied topology; a SAVE is in the class too, less obviously -- it changes no
    // parameter, but the processor's `onSaved` hook calls `syncCommitted`, which clears
    // `pendingGestureCommit`, and the interrupted transaction's undo step is simply gone.
    //
    // The processor supplies this; it returns true when it has QUEUED the command to run at the
    // end of the transaction, in which case the caller returns having done nothing. Empty (or
    // false) means proceed exactly as before. The lambda re-enters the PUBLIC entry point, so a
    // relative `step` recomputes its row from the state it will actually act on rather than from
    // the mid-transaction one -- which is ADR-0036 section 23's rule, kept.
    // ROUND 28 (Devin R802-807) REPLACED THE PREDICATE WITH THE PROCESSOR'S OWN ADMISSION, and the
    // paragraph above is still the reason the DEFERRAL exists -- what changed is that a transaction
    // is no longer the only thing a preset command must wait for. A preset load is a whole-sound
    // replacement (section 24): it blocks on the replacement lock through `applySoundTree` and
    // `applyDefaults`, and a host that pumps its message loop from a parameter dispatch can deliver
    // the click that starts it while a host thread holds that lock and waits for the parameter's
    // `listenerLock`. `StateCommandGate` is the one door for that -- see `src/StateCommandGate.h` --
    // and it also carries the DRAIN this class used to ask for separately through `adoptPending`,
    // which is why that hook is gone: the drain must happen before the lock and never underneath it.
    //
    // Non-owning; the processor outlives this manager. Null in a manager no processor wired up, in
    // which case every command runs synchronously exactly as it did before round 25.
    const anamorph::StateCommandHooks* stateCommand = nullptr;

    // Build the gate for a preset command. `retry` re-enters the PUBLIC entry point, so a relative
    // `step` recomputes its row from the state it will actually act on rather than from the
    // mid-transaction one -- ADR-0036 section 23's rule, kept.
    [[nodiscard]] anamorph::StateCommandGate stateCommandAdmission (std::function<void()> retry,
                                                                    bool drainFirst = true,
                                                                    const std::function<void()>& afterDrain = {}) const
    {
        static const anamorph::StateCommandHooks unwired {};   // no processor: admit everything
        return anamorph::StateCommandGate { stateCommand != nullptr ? *stateCommand : unwired,
                                            std::move (retry), drainFirst, afterDrain };
    }

    // Fired by saveUser() after the new name/identity/baseline are in place. A save changes no
    // parameter value, so the processor's gesture-gated coalescer never notices it and its
    // `committed` snapshot would keep the PRE-save name, baseline and identity forever -- the
    // next undo would then restore them and yank the tick back onto the row that was current
    // before the save. Re-baselining here creates no undo step, which is right: saving is not a
    // sound change. Empty when no processor wires it up (safe to skip).
    std::function<void()> onSaved;

    // D-2 round 10 (ADR-0036 §18). Fired before this manager DERIVES a decision from its
    // own current selection -- step()'s "the row after this one" -- so the processor can
    // adopt a host restore that is still pending from another thread first. The same rule
    // as the A/B toggle's: a relative target computed from a selection a pending restore
    // is about to replace is a decision about the wrong session, and load()'s own drain
    // (through onAboutToLoad) comes AFTER the index has been chosen, too late to help.
    // onAboutToSave below is the save path's instance of the same rule.
    //
    // ROUND 28: the hook is GONE and the rule is not. `admit` above drains -- with the
    // non-blocking arm, outside any lock, and refusing the whole command if the cell is not empty
    // afterwards -- at the top of `load`, `loadFile` and `step`, which is where `adoptPending` was
    // called and one statement earlier than the deferral it followed. `loadAdopted` passes
    // `drainFirst == false` for the same reason it was never given the hook: `step` derived its row
    // from the session the first drain established, and a second drain would move the selection
    // under a chosen row (section 23).

    // Test seam: fires inside `step`, at its LAST OBSERVATION POINT -- after the drain that
    // makes the selection authoritative and before the target row is derived from it. A test
    // lands a restore here to prove the row it loads cannot come from a session the step never
    // observed. Empty in every shipping path.
    std::function<void()> beforeRelativeTarget;

    // Test seam (0.9.9): fires inside `parseSoundFile`, AFTER the size check and BEFORE the read.
    // That is the one point at which "another process replaced this file" is reproducible at all,
    // and both of the defects this seam exists for live there: a file that grows past the size cap
    // between the check and the read, and a row that parses on the candidate pass and no longer
    // parses on a second one. A test that could only hope to land such a replacement by racing a
    // real thread would be a race to lose, so the interleaving is made exact instead -- the same
    // reasoning, and the same shape, as `beforeStateCapture`. It is handed the file so a test can
    // act on the one read it cares about. Empty in every shipping path.
    std::function<void (const juce::File&)> beforePresetRead;

    // THE OWNER'S WHOLE-SOUND REPLACEMENT LOCK (ADR-0036 §24, round 17), set by the processor at
    // construction. A preset load replaces the live sound one parameter at a time, and the sound
    // half of a host thread's restore decode does the same on ITS thread: unexcluded, the two
    // interleave and the live parameter set ends up holding values from both sessions. Held for
    // exactly as long as a replacement is writing -- the tree-shaped one in `applySoundTree`, and
    // the two-part factory apply in `loadAdopted` (defaults, then the table's overrides), which is
    // one replacement and not two. Never taken by the audio thread; null only in a unit context
    // that constructs a manager with no processor behind it.
    const juce::CriticalSection* soundReplacementLock = nullptr;

    // Test seam: fired from inside a whole-sound replacement's write loop, wired by the processor
    // to its own `seams.insideSoundReplacement` so ONE seam covers every replacement the plug-in
    // performs, wherever the loop lives. **It fires with the §24 replacement lock HELD**: a harness
    // may sample state or ARM another thread from here, but must never join or wait on a thread
    // that itself performs a whole-sound replacement -- that thread is blocked on this one.
    // Empty in every shipping path.
    std::function<void()> insideReplacement;

    // Completion of a whole-sound replacement -- the processor's soundSetGen bump (§14). Called
    // from INSIDE the §24 scope at the end of each preset write loop, never from `onLoaded`
    // afterwards: a host thread released from the lock in the gap between the two would sample a
    // `begin` this load had already invalidated, read a CLEAN token for a sound it no longer owns,
    // and the adoption would then re-install its restore over the preset. Empty when no processor
    // wires it up.
    std::function<void()> noteReplaced;

    // D-2 (RISK-007). Fired by saveUser() AFTER the file is written and BEFORE any of
    // this manager's metadata moves, so the processor can adopt a host restore that is
    // still pending from another thread first: the save then lands on top of the
    // restore, in the order the two events actually happened. (load()/loadFile() are
    // covered by onAboutToLoad, which already fires before their first mutation.)
    std::function<void()> onAboutToSave;

    // TEST SEAM (D-2 round 9, widened in round 10). Fired immediately before a clean
    // BASELINE is fixed: by saveUser() before the ONE state capture the file and its
    // baseline are both derived from, and by load()/loadFile() after the preset's sound
    // has been applied and before its baseline is set. Empty in production: one null
    // check, on a non-audio path, exactly like the processor's own seams.
    //
    // It exists because the defect this round closed lived in the gap between two reads,
    // and a test that can only hope to land a mutation in that gap is a race to lose.
    // With the seam the interleaving is exact and repeatable: State test 52 mutates a
    // sound parameter here, which in the DEFECTIVE implementation falls between the
    // signature read and the state copy (bytes and baseline then describe different
    // sounds), and in the fixed one falls before the single capture, where it is simply
    // part of what gets saved. The seam therefore discriminates rather than merely
    // executing -- which is the property a regression for an ordering defect has to have.
    std::function<void()> beforeStateCapture;

    // D-2 (RISK-007). Fired on the message thread after ANY change to the metadata
    // this manager owns -- the name, the identity and the clean baseline -- from
    // every path that changes them: load, loadFile, saveUser and setMeta (which is
    // also how a host restore adopts). The processor republishes its snapshot from here,
    // so an off-message-thread save can never read a stale name or identity.
    // Fired after the fields are set and before onLoaded / onSaved. Empty when no
    // processor wires it up (safe to skip).
    // Only a completed write changes what earlier states of that file
    // compare against. Restoring metadata never grants that authority.
    struct MetaChange
    {
        enum Kind { adopted, saved } kind;
        juce::String requested {}, original {};
    };
    std::function<void (const MetaChange&)> onMetaChanged;

    // S10: set by the processor -- generation counter of the sound-parameter
    // values, bumped on every value change. Lets isDirty() reuse its last
    // BUILT signature while provably nothing changed (the comparison against
    // sigAtLoad stays live, so load/save/undo need no invalidation hooks).
    // Empty when no processor wires it up -> isDirty always rebuilds (safe).
    std::function<juce::uint32 ()> soundParamGeneration;

#if defined (ANAMORPH_FIXTURE_DIR)
    // Compiled only into the nonshipping State/fuzz targets. The State harness
    // installs its disposable directory before constructing any processor.
    static void setTestPresetDirectory (const juce::File& directory) { testPresetDirectory() = directory; }
    static juce::File& testPresetDirectory() { static juce::File directory; return directory; }
#endif

private:
    // ROUND 27 (R640): the halves the public entry points split into. `applyParsedFile` is
    // everything `loadFile` used to do after its parse, and `writeUserPreset` everything
    // `saveUser` used to do after its name check -- so the deferred execution and the synchronous
    // one run the SAME code and cannot drift apart.
    void applyParsedFile (const juce::File&, const juce::ValueTree& sound,
                          const std::function<void (bool)>& completion);
    SaveResult writeUserPreset (const SavePlan&);

    // ROUND 28 (R802-807): the DEFERRED halves of the two above, each re-taking the admission its
    // public entry point took. A deferred command is replayed by the processor's flush, which holds
    // nothing and has already released its own try -- so a retry that ran the body directly would
    // reach `applySoundTree`'s blocking acquisition unguarded, which is the finding by a second
    // entrance. `drainFirst` is true on both: by the time a deferred command runs, the restore its
    // first attempt could not adopt may well have arrived.
    void applyParsedFileAdmitted (const juce::File&, const juce::ValueTree& sound,
                                  const std::function<void (bool)>& completion);
    void writeUserPresetAdmitted (const SavePlan&, const SaveCompletion&);

    // Stands in when no processor wired one up, so the ScopedLock always has an object to take.
    // Never contended in that case: without a processor there is no host restore thread.
    juce::CriticalSection fallbackSoundLock;

    // The §24 lock to take: the processor's. The stand-in exists only so the ScopedLock always
    // has an object, and taking it would mean this manager is excluding against NOTHING -- a
    // wiring mistake that would otherwise be invisible, since the lock still succeeds. Asserted
    // rather than tolerated: every manager this plug-in builds has a processor behind it.
    const juce::CriticalSection& replacementLock() const noexcept
    {
        jassert (soundReplacementLock != nullptr);   // the processor must have wired it (§24)
        return soundReplacementLock != nullptr ? *soundReplacementLock : fallbackSoundLock;
    }

    void applyDefaults();
    // Would this row load, asked WITHOUT moving anything? `step` needs the answer before it
    // commits to a row, so that the one `loadAdopted` it finally makes is the one that owns the
    // completion -- a skip loop that learned the answer from `loadAdopted`'s own result would have
    // to decide what to do with a `deferred` whose retry carries no completion. A factory row
    // resolves its id; a user row is parsed.
    //
    // IT RETURNS THE PARSED TREE, AND UNTIL 0.9.9 IT RETURNED ONLY A `bool` -- with the comment
    // here arguing that reading the chosen file twice "is not worth an extra entry point to
    // avoid". That judgement was about COST and it missed a correctness question: between the two
    // reads the file can change, and a row that answered `true` here could then fail to parse in
    // `loadAdopted` -- turning a skip that was working into the wall it exists to remove. The
    // candidate's tree is now carried into the load, so the decision and the load describe the
    // same bytes and the window does not exist. It is also one read instead of two, which is the
    // lesser half of the reason. A FACTORY row carries no tree: it has no file, so nothing about
    // it can change under the step.
    struct RowCandidate
    {
        bool            loadable = false;
        juce::ValueTree sound;          // the user row's preset; invalid for a factory row
    };
    RowCandidate examineRow (int index) const;
    int indexOfEntry (const Entry&) const;
    // `loadAdopted` with the user row's preset already in hand. Private because the carried tree
    // is only ever the one `examineRow` just produced for THIS index: a caller that supplied some
    // other tree would load a sound the row does not name.
    OpResult loadAdopted (int index, const juce::ValueTree& preParsed,
                          std::function<void (bool)> onComplete);
    // Parse a preset file into its sound tree, or return an INVALID tree if the
    // file is not an Anamorph preset. Both loaders resolve through this, so the
    // root-type rule cannot hold on one path and not the other (ER-STATE-24).
    juce::ValueTree parseSoundFile (const juce::File&) const;
    // PRECONDITION: `state` has already been accepted by parseSoundFile. This
    // function cannot tell a foreign tree from ours -- it looks parameters up by
    // the `id` PROPERTY, which matches under any root -- so the type check has
    // to happen before it, not inside it.
    void applySoundTree (const juce::ValueTree& state);
    void resetSolo();                                // force the per-band solo off (#9)
    juce::String soundSig() const;

    juce::AudioProcessorValueTreeState& apvts;
    juce::Array<Entry> list;
    juce::String current { defaultName() };
    Selection    sel;                   // identity of `current` (#4); unknown after a session restore
    juce::String sigAtLoad;
    mutable juce::String cachedSig;     // last signature built by isDirty() (S10)
    mutable juce::uint32 cachedSigGen = 0; // generation it was built at; 0 = never

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (PresetManager)
};

} // namespace anamorph
