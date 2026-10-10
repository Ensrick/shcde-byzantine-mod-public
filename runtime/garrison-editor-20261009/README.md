# Imperial Garrison click diagnostics

Author: the editor button was visible, did not look disabled, and did nothing
when clicked. Ordinary buildings could still be selected and placed. Follow
S-GARRISON-01/G-01 and [INCIDENT.md](INCIDENT.md). No gameplay cause is established.

This committed recipe upgrades only the actual installed Garrison0.5.5.2 DLL to
0.5.5.3. The newer uncommitted sibling project is not its build input. One existing
method changes; two private helper methods and a static diagnostic counter are
added. All original layouts, other261 methods, resources and references remain
exact. In particular, quiet native page animation remains intact and no sound
producer is restored. Current bow/hurt/dialogue files are protected by the shared
installer's complete plugin/config inventory.

`GARRISON_CLICK schema=1 stage=...` is capped at64 messages per process session.
Stages: entry, reject-viewmodel, reject-hidden, reject-disabled, native-paused,
native-unpaused, director-missing, begin, cursor-armed, cursor-not-armed. Logging
and diagnostic context exceptions are contained. Only actual click attempts
produce these messages; no update-loop diagnostics, hook, native write or input
is introduced. The pause getter contract is pinned to a plain Boolean field read.

`DiagnosticsTool test` interprets the actual before/candidate Place instruction
streams for16 combinations; UI getters and the native Begin boundary are modeled.
It establishes parity of protected gate evaluation/Begin/warning and new gate
coverage, not Noesis hit testing or live mapper activation. Five corruption
controls reject foreign IL, altered Place/helper/layout/version. The old baseline
fails the new diagnostic contract. `TraceProbe` runs the actual candidate Emit
helper with the installed BepInEx logger, checking the budget and containment of
missing/throwing logging. It does not initialize a plugin or Unity/native runtime.
The actual installed SDK's smoke checks separately verify event delivery/reflection.

Build from a committed export:

```text
python runtime/garrison-editor-20261009/release.py build --game <game> --source-ref <commit> --baseline <preserved DLL> --out <fresh stage>
python runtime/garrison-editor-20261009/release.py install --game <game> --plan <stage/plan.json> --dry-run
python runtime/garrison-editor-20261009/release.py install --game <game> --plan <stage/plan.json>
```

The promotion wrapper pins export sources/recipe/candidate/SDK/SE, repeats the
scope and whole ABI gates, then uses the committed shared installer for its lock,
game/process guards, exact backup, protected inventory, post-write whole native
ABI and receipt. Rollback uses `tools/abi/rollback_abi_migration.py --receipt
<original receipt> --dry-run` before any restore. No asset/config update is made.

The author alone tests the editor. After clicking Garrison and an ordinary
Barracks in the same session, use `collect.py --game <game> --out <fresh ignored
capture>` to preserve the existing log and report gate stages. Missing diagnostic
messages do not establish successful behavior. Read the session's loaded version,
not just the DLL currently on disk. Keep the issue OPEN until a causal correction
and the author's verdict on that corrected installation exist.
