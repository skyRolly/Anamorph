# Native Intel AppKit callback observer (nonshipping)

This branch is based on main `4c585246ba0812ba76e3c0d9692d40d7ab9733db`.
It is a one-execution diagnostic for the failed AppKit replay in
[job 151362620151](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/job/151362620151),
not a release candidate or a replacement for Build & Validate. The original
Intel DSP and State suites passed; the subsequent replay failed while waiting
for a queued text callback. The original executable was not retained.

The observer adds a trivial, bounded heartbeat before the existing queued text
callback, records the callback's entry, SafePointer state, insertText entry and
return, publication, callback tail and the next enclosing pump return. It
records thread, AppKit and run-loop context, CF result counts and dequeued-event
counts. A dequeued event count does not prove its handler returned.
The callback-tail flag is the last test statement, and the pump-return flag is
observed after the enclosing pump call returns; neither is an OS-level trace of
the machine instruction that returns from the callback. Stage output is flushed
so a hang inside insertText can leave partial evidence. A blocked callback can
also prevent the inner wait from reporting a final snapshot; the outer 120-second
process timeout then records a timeout and preserves the last flushed stage.

The original text callback, SafePointer condition, insertion, completion flag,
three-second wait, assertion and following confirmation assertions are kept.
The heartbeat, additional pump and logging can change scheduling or focus, so
a passing observation is only bounded nonreproduction. The stage classifier
describes observations, not proof of an underlying product defect. The
standalone C++ observer controls and source-contract omission controls must
pass before the one native replay starts.

The branch-only `build.yml` push exclusion prevents an unrelated full matrix
on this disposable branch. The existing main workflow, assertion, timeout and
release gate are unchanged and remain failed for the original run. The
dispatch workflow uses the same native Intel label and Release configuration,
including the original build number and no compiler launcher. It records the
diagnostic binary and build inputs before one focused execution. This branch
must not be merged into the product.
