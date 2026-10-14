# Case-local terminal handle correction

G59 rendered its full 144-frame rear bank, then its monitor refused a
`QueryFullProcessImageNameW` access-denied error. The existing helper already
handles that exact error **after** the original process handle is signaled.
Its narrow filter matches the recorded native error, so the production source
path indicates that the immediate exit probe still returned `WAIT_TIMEOUT`.
The helper killed the same retained child during cleanup. The original receipt
does not record that boundary's actual wait state or native exit code; these
remain unknown, and the stdout footer cannot prove exit zero.

The separate `owned_process.py` adds at most 0.5 seconds of terminal grace after
the exact query error and earlier identity/creation/priority proof. It waits
only on the original retained Popen object, checks the existing RAM and wall
limits during the grace, and accepts only a signaled original handle with a
successful exit-code query and a matching retained Popen wait result. A still
live, unproved, resource-limited or mismatching child remains refused. Callers
must still reject nonzero exit codes. This copy does not alter the frozen
`signature_memory/owned_exit_v1` helper or any running job's dependencies.

`test_pre_signal.py` executes the actual old and proposed monitor functions
with controlled kernel/Popen timing. Eleven cases pass: old pre-signal failure,
new signal after 150 ms, persistent denied live process, initial ownership
failure, other query/error, failed exit proof, RAM/wall limits, mismatching exit
codes and retained nonzero exit for caller refusal. These are boundary fixtures,
not an actual future native-render lifecycle pass. Use only in a fresh frozen
case after root grants the native slot.

G59's original output was separately revalidated by the unchanged full output
validator: all PNGs, receipts, hashes, decoding, phase/framing/source guards and
actual render settings passed. `OUTPUT_REVALIDATION_G59.json` in the owned D
review area binds its original failed evidence and explicitly allows only
offline visual review, with native exit unknown and export disallowed. The
failed process receipt and logs stay unchanged; there is no forged clean
`COMPLETED.json` or rerender.
