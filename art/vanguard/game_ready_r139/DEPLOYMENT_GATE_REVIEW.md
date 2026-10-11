# R139 gate orchestration correction

The extra fresh `--env` whole-stack check on October11 changed resolution but
analyzed the installed .66 targets, rather than the .67 candidate. The explicit
candidate-hash assertion correctly failed. The following orchestration call
nevertheless continued to the guarded installer. That ordering error is a
failure of this session's orchestration and is preserved in the actual readback
record; it must not be described as a passing immediate candidate gate.

The original exact .67 preflight/review had passed. The guarded installer
separately verified the candidate binding, expected baseline under the shared
lock, protected4588 other files, and passed whole27-assembly native ABI after
installation. Exact installed hash/137 Vanguard asset checks and another full
readback passed. There is no observed broken installed assembly; the failure
does not justify inventing a gameplay result or concealing the bad gate call.

`preinstall_gates.py` now explicitly replaces the Units target among every
current assembly, supplies the candidate binding first, and requires its exact
hash once plus complete stack cardinality. It runs checked prerequisites in one
process. `guarded_install.py` runs that gate, dry-run and actual installer as one
checked sequence: a failed prerequisite raises and prevents any later command.
The original wrong-target report and wrong stack-count control both fail; the
actual installed report passes. A real failed child-process control verifies
that a later write command is never invoked. These controls do not execute the
game, and the new wrapper was not used retroactively for the completed install.

The exact-candidate whole27 target readback and complete official dependency
stack pass. Full Vanguard art coverage remains RED and live acceptance pending.
Use the checked wrapper for any future deployment of this narrow bundle; do not
issue separate dependent calls without checking exit status. These tools are
specific to R139 and do not authorize replaying stale baselines.
