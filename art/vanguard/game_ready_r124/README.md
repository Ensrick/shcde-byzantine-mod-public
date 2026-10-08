# Vanguard current-model deployment R124

Author authorization: "Ok, install" (2026-10-08). R123 completed the final
current-model gait/idle atlas; its failed/old baseline and staged receipts stay
unchanged. This release freezes the actual installed Sentinel R78/0.1.58 sources
and applies the same isolated Vanguard visual delta, retaining the Sentinel
handoff, gameplay and paid recruitment changes. SE2.14.1 is already installed.

Version 0.1.60 skips the reserved Fire release number; no Fire correction is
included. Every build/install pins the actual baseline and refuses a concurrent
change, requiring a rebase rather than overwriting another session's work.

Build from this committed directory with `build.py --plan PLAN --commit COMMIT
--version 0.1.60`; deploy using `install.py --plan PLAN`, first with `--dry-run`.
PLAN references the finished R123 output and the newly captured actual baseline.
All art pixels/masks remain the inspected R123 exports. Current-model dig is
blocked; climb/throw/death export remains separate. Never claim full completion.

The committed text guard accepts only Git LF/CRLF conversion; actual material
changes still refuse. Binary, source-inventory, dependency and baseline hashes
remain exact. Production fixtures are the original installed snapshot bytes.
Shared lock, process guards, before/after whole-install compatibility, rollback
and journal are mandatory. The author launches the game and provides acceptance.
