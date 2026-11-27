# Cataphract first art test0.1.0

Author2026-10-22: get one appearance and both mace and lance into the game;
keep the approved animations. This isolated companion binds only to saved
`byzantine:cataphract` identities in the exact installed Units assembly.
Ordinary Knights, other units, stats, dialogue, sound and the shared DDS/runtime
packages remain unchanged. Saved weapon choices remain intact. Cosmetic horse,
armor and shield pools are intentionally deferred for this first test.

Appearance: regular steel full-scale rider/horse, Black horse, small round
white-flower shield. Native team shader and source material masks provide player
color. No generated illustration, manual sprite masks, new motion keys or live
modifier-hierarchy facing turns are used. The special Black-owner material bank
is deferred with the full appearance pools; this bank uses the approved regular
neutral team-material recipe for all owners.

The seventeen tracks in `art/cataphract/production/first_test_20261022/plan.py`
retain source time, recovery and corpse endpoints. The companion maps the native
carrier state to complete source clips using simulation ticks, retaining the
long cloth/plume period instead of squeezing it into old native slot counts.
The native carrier still decides gameplay and damage cadence. A held native
melee state may continue the complete art cycle; animation does not create extra
damage. The editor ghost uses this art only while this exact unit is armed.

Startup verifies the installed Units SHA, private named metadata contracts,
closed asset inventory and full phase/facing coverage. Missing/incompatible
inputs refuse this presentation and retain existing unit art. Lazy page loading
and inactive-track eviction target384MiB; simultaneously active tracks are
retained and can exceed that target. This is a first-test limitation, not a hard
memory cap. BZSTAT diagnostics distinguish readiness, matching identities,
assigned source phases and post-camera assignment; author pixel/feel review is
separate. Unknown native slots retain existing art.

## Diagnostic allocation check

The existing `build_check.py --phase lifecycle` runner exercises `normal`,
`delay`, `hash`, `missing`, `bound` and `observe` through the same
[lifecycle fixture](checks/Lifecycle.cs). Observation identity is the same
(global ID, action, match) tuple with ordinal action equality and the existing
64-sample cap. In a controlled .NET 9.0.13 fixture using Unity/native/MonoMod
doubles, 4,096 warm duplicate AfterCamera observations allocated 524,288 bytes
before and zero after the typed-key change; both positive controls allocated
11,264 bytes. This covers the duplicate diagnostic branch without painting or
new-sample logging. Separate timing was 5,117 to 8,833 ticks at 10 MHz, showing no
speed or FPS improvement. Bound allocation remains 4,128,768 bytes in both
cohorts: fresh immutable records and snapshot behavior are retained. No real
Unity destruction/fake-null, Full-variant, shipping-net481 performance, startup,
installation or live-game acceptance is established by this fixture.

## Units requalification (0.1.1.1, 2026-11-27)

`UnitsBridge` refuses any Units DLL whose SHA-256 differs from `art*/units.sha256` (G0 run-20261127-134657 refused
Units 0.1.77.1 this way). That file cannot be re-pinned as data: `CatDdsBank` folds its hash into the compiled
`SourceInventory` check. 0.1.1.1 (side branch `claude/cataphract-01111-units-binding-20261127`, from the installed
23010213) therefore accepts exactly Units 0.1.77.1 (`9b16af35`) besides the pinned 0.1.77 (`442ae56e`), after
`units-binding-0.1.77.1/` proved every referenced and reflected Units member identical and ran the actual bridge
against both DLLs and an unqualified control. A future Units change needs the same check and a new accepted hash in
the same bundle; the next CataphractTest built from main must carry this acceptance or re-pin. Find dependents with
`py -3 tools/abi/find_dependency_pins.py --game <game> --dll <each replaced DLL>`.

0.1.1.2 (side branch `claude/cataphract-01112-units-binding-20261127`, on 0.1.1.1) adds Units 0.1.77.2 (`c1eca5d8`,
APIShared exact identities) to the accepted set, keeping 0.1.77.1, after the same checks
(`units-binding-0.1.77.1/checks-output-0.1.1.2.txt`, 24/24, now with `--also` for further accepted DLLs). The
pin finder also reports a CataphractTest DLL itself once it contains an accepted hash, so the next Units bundle
sees this dependent automatically.

0.1.1.3 (side branch `claude/cataphract-01113-units-binding-20261127`) adds Units 0.1.77.3 (`28e13b34`, PERF-02b). That
Units build adds an `ArtShown` field to `UnitSprites/Binding`; the bridge reads only `UnitId` and `Chimp` there, so the
check now proves those two fields and the type's kind unchanged and lists the added member instead of refusing it.

## Reproduce and install

1. Commit the runtime sources. Run `release.py qualify --ref <commit> --out
   <fresh-owned-directory>`. This exports only this small source family from Git,
   runs the production build, actual installed dependency metadata tests and
   production lifecycle checks with explicit simulated Unity/native boundaries.
   Safe .NET settings exist only in copied child environments. Persistent
   User/Machine environment values/types are verified unchanged.
2. Complete all native sprite producer jobs. Partial/pilot exports cannot ship.
   Run `release.py package --qualification <qualification.json> --art <complete
   art-directory> --out <fresh-bundle>`. It verifies all17 source receipts,
   frames, page hashes and source preservation, and makes a closed install plan.
3. Run `release.py install --bundle <bundle> --evidence <fresh-directory>
   --dry-run`, then without `--dry-run`. It rechecks official SE currency and
   dependency hashes, and uses the maintained committed ABI installer with its
   shared lock, exact other-file inventory, journal, post-install native ABI
   checks and rollback. It adds only `BepInEx/plugins/ByzantineCataphractTest`.
   A present target requires a separately reviewed explicit upgrade plan.
4. Before author testing, run the maintained private-desktop G0 and relevant
   batch S1 diagnostics against this actual installation. Use a previously
   qualified committed selftest harness. Do not build a dirty shared harness,
   activate the desktop, send input or launch on the author's desktop. Record
   startup/menu progress, errors, timeout/memory and actual Cataphract observations.
   An unrelated baseline failure remains a failure with its actual scope.
5. Roll back only this installation using
   `tools/abi/rollback_abi_migration.py --receipt <install-receipt>`; the retained
   receipt names every owned file/hash and the preserved baseline. Keep later
   changes safe: the maintained rollback refuses changed installed targets.

No build/check is game acceptance. An installation with a blocked native launch
remains pending, and the author approves visible appearance/animation in-game.
