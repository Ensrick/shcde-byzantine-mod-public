<!-- byzantine-defect: PERF-01 -->
## Report

On 2026-10-12, the author reported that Stronghold Crusader DE now takes approximately three full minutes to start. The delay is unacceptable for normal play and testing.

The author initially suspected contention from many AI agents working, but reports the slow startup as a continuing problem. Neither agent contention nor any plugin is an established cause. The approximate duration is an author observation; launch-to-ready timing and the exact slow startup phase have not yet been measured.

This report followed installation of Byzantine SDK 1.0.0.3 for the Garrison lifecycle fix. That sequence does not establish that the SDK change caused the slowdown. Track launch performance separately from Garrison placement issue #16.

## Investigation and completion criteria

- Preserve an affected startup log and the installed versions before making changes.
- Measure launch-to-usable-menu time and the major initialization phases; identify where the delay occurs.
- Compare repeatable baselines on the same system and record cache state and concurrent workload. Use evidence to distinguish game, loader, asset, plugin and system costs.
- Correct the identified bottleneck without sacrificing required mod behavior, and demonstrate a substantial measured reduction on repeated launches.
- Keep this issue open until the author confirms acceptable startup time on the corrected installation.

No performance fix or game launch has been attempted for this filing. Any live tests remain with the author; existing read-only logs and offline analysis can be used without disrupting their work.
