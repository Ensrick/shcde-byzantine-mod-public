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

The original filing preceded profiling. Subsequent read-only evidence brackets frontend linkage at 177.813 seconds and two major main-thread intervals around troop artwork at 140.313 seconds combined. An audit of the actual installed loaders identifies 520 eagerly decoded PNG references and 270,314 Sprite creations. Estimated RGBA32 page data is 20.319 GiB; this is theoretical, not a measured memory peak. See [the preserved incident and correction boundary](../../../runtime/startup-art-20261012/INCIDENT.md).

The author has made concurrent memory pressure a blocking priority. They report the delay with and without background tasks, including the present Claude Handicap support shell. Leave all those tasks running. An isolated metadata-first, demand-loaded artwork correction is being prepared against the exact installed DLLs. It must preserve required visuals/gameplay, pass actual production regression and independent review, and be installed through the shared guard. Issue remains OPEN pending measured author confirmation.

No game has been launched for this investigation. Live tests remain with the author; logs and offline analysis can be used without disrupting their work.

## Installed candidate

Preview 0.1.11 and Units 0.1.70 were installed from source 0fcff847ebb2017c5f3f4b82a70a41e8440d290b after independent exact-byte review, committed production tests and native compatibility checks. Only those two DLLs changed. Whole-install post-write native ABI and rollback dry run passed; 4955 other plugin/config/art files were preserved. [Installation, scope and test receipt](../../../runtime/startup-art-20261012/INSTALL.json). No game launch or desktop input was performed. Startup duration, first-use behavior and launch memory remain for the author to confirm.

## Continued delay after installation

The author reports: “It took a very long time.” Record this as **FAILED live review / OPEN**, separately from the historical installation. Latest logs and exact installed files were preserved before further work. Preview 0.1.11 and Units 0.1.70 loaded in the 15:01 session. Its SE Awake-to-frontend-link interval is 56.901 seconds, compared with 177.813 seconds previously; this is a log-stage comparison, not a full launch/usable-menu benchmark. Two former art intervals still bracket 40.069 seconds of initialization. No further runtime changes have been made. See [the follow-up incident](../../../runtime/startup-art-20261012/FOLLOWUP_2026-10-12.md) and [sanitized capture inventory](../../../runtime/startup-art-20261012/FOLLOWUP_CAPTURE.json).
