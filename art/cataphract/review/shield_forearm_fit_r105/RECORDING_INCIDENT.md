# R105 tracking postcommit assertion

The art correction was committed as a72173e620c725c679a1b8db60374d6049da06c4.
Its native scenes, exact source preservation, review media and verified backup
are unchanged. No game/runtime files were written.

Before recording, the shared work-item validator reported a pre-existing
ISSUES.md / structured-list mismatch. The orchestration mistakenly continued
into the record command instead of inspecting that failed prerequisite.
The private-index commit still included only R105 files and the three owned
evidence fields. Its postcommit --render invocation synchronized the generated
display to the current structured list; the following byte-equality assertion
failed because that display had already differed before recording. The tool
preserves bytes outside its generated section. The current board validates;
no issue statuses or acceptance values were assigned by this correction.

The previous helper and exact postfailure tracking hashes are preserved in
`_work/record_failed_01.py` and `_work/commit_failure_01.json`, as well as the
original verified R105 backup. The pre-render working display was not separately
snapshotted; do not claim byte-exact preservation of that generated section.
Do not restore older foreign rows over the current authoritative structured
records or sweep the generated display into this session's commit.

Narrow hardening: the record helper now computes the production renderer's
expected section from its predicted owned-row update and refuses a mismatch
before moving HEAD or writing shared files. `check_record_preflight.py` executes
that actual guard: the current matching board passes and an injected mismatch
is rejected without writes. Sequential orchestration must inspect a prerequisite
exit code before invoking a dependent mutation. This is single-agent review;
it does not describe an independent reviewer or broaden art/game acceptance.
