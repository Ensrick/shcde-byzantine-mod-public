# Imperial Garrison mapper boundary probe

**INSTALLED SDK1.0.0.1 diagnostics — not a placement correction.** See [installation receipt](INSTALL.json) and [independent review](INDEPENDENT_REVIEW.md). Author October11: clicking the
editor Garrison still does nothing. The preserved actual0.5.5.3 log proves the
button callback and its gates work, then no SDK mapper event/action follows.
[Incident and acceptance matrix](INCIDENT.md). Keep G-01/S-GARRISON-01 OPEN.

This recipe instruments actual SDK1.0.0 into BepInPlugin1.0.0.1, preserving its
assembly identity1.0.0.0, every public API, all original layouts/resources/refs,
255 other methods and all native hook code. Four existing managed methods gain
read-only boundary traces; five private helpers are added. Garrison, Units,
Naval, audio/configs/art and official SE remain byte-exact. No native/global game
write, new detour, forced cursor, stone bypass or sound producer is introduced.
The SDK's historical ready text still prints1.0.0; use BepInEx's loaded plugin
version and installed hash to identify the diagnostic version.

`GARRISON_MAPPER schema=1 stage=... mapper=87 value=...` is capped at64 records per
process, shared across this probe. It stays inactive until the explicit mapper87
SDK Begin attempt; ordinary Barracks use beforehand cannot spend its budget.
The64th record is an explicit budget-exhausted marker: later missing stages are
unknown coverage. It records actual loaded game/SDK MVID metadata,
availability and Unity-shell gates, dispatch before/after, action/subaction,
mapper-hook entry, native result and successful/error event emission. Preview
frames and other mapper IDs do not log. After activation, committed Barracks mapper87 clicks record
pre/native-ownership/post stages; ordinary Barracks calls can appear too. No
file I/O or reflection runs in the frame/placement preview path. Metadata is
read only on the explicit Begin call, only for87 and while budget remains.
Logger/metadata errors are contained; original SDK errors/returns remain native.

Interpret one author click with the accompanying existing Garrison stages:

| Last observed boundary | Empirical implication |
| --- | --- |
| sdk-available=0 | SDK no longer available; sdk-uninstall locates lifecycle disposal if captured. |
| editor-shell-null=1 or controls-shell-null=1 | Actual Unity instance disappeared at SDK entry. |
| dispatch-enter with no hook-enter | Native dispatch/managed-detour reachability failed; read actual loaded MVID and action-after. |
| native-result with no Garrison OnStarted | Event delivery/observer identity failed; event-raised/error distinguishes emission. |
| action-after=5 with subaction other than87 | Native tool selection differs; never force its value. |
| Garrison armed plus placement-pre/post | Cursor activation succeeded separately from committed prefab placement. |

The expected game MVID is29ade4ef-f587-422f-a1eb-f81dff066e0a. A different loaded
MVID requires auditing that actual binary; a duplicate outdated Assembly-CSharp
exists under a third-party plugin. Its presence alone does not establish loading.
The probe does not decide cause or success from a general ready line.

Build from an isolated committed export, then root coordinates review/promotion:

```text
python runtime/garrison-editor-20261011/release.py build --game <game> --source-ref <commit> --baseline <captured SDK> --out <fresh stage>
python runtime/garrison-editor-20261011/release.py install --game <game> --plan <stage/plan.json> --dry-run
python runtime/garrison-editor-20261011/release.py install --game <game> --plan <stage/plan.json>
```

The committed wrapper rechecks exact source/baseline/candidate/native contracts,
fresh official SE currency and all installed consumer pins, then uses the shared
ABI installer lock/process guards, one-file backup, full protected inventory,
post-write whole native ABI and receipt. An exact consumer hash/contract change
invalidates staging; no SDK dependency upgrade is made. Rollback uses
`tools/abi/rollback_abi_migration.py --receipt <receipt> --dry-run` before restoring
the prior SDK, with all other files unchanged. Do not launch/control the game.

Tests run actual before/candidate Begin IL for96 controlled boundary cases;
actual CLR StartMapperHook and R3 events for6 native results,48 actual placement
argument/claim/mouse/preview cases, native-throw/finally and observer-error
injections; actual helper64/200 cap, metadata and logger failure containment;
five corruption controls. Native trampolines and UI dispatch are simulated, no
Unity/native calls or plugin/detour constructors run. These tests prove protected
managed behavior and diagnostic scope, not startup coexistence or live placement.

## October11 installation

Installed from05e84febf0, exact reviewed33093fe2 candidate, with the game closed
and the root shared lock held across consumer/currency checks and promotion.
Whole native ABI PASS26/5 pre-existing warnings;4571 other plugin/config files
preserved, one-file backup and exact rollback dry run PASS. No game start/input.
The source preparation and earlier failed receipts remain history. One author
Garrison click is needed for real boundary evidence; placement remains OPEN.
