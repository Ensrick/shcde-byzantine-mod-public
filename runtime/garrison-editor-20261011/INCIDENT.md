# G-01 / S-GARRISON-01 October11 failed live review

Author: “I still can't click and place the barracks in the editor. Clicking on
it does nothing.” State: FAILED live review of Garrison0.5.5.3; gameplay fix
unidentified. SDK1.0.0.1 diagnostics PROPOSED, uninstalled at source preparation.

## Preserved evidence

Parent capture2026-10-11T12:24:05-05:00 froze13 stable files. Raw paths/logs remain
ignored in `_work/editor-rejection-20261011`, with before/captured/after hashes.
Actual launch12:13 loads Garrison0.5.5.3 and SDK1.0.0/SE2.14.1. Existing native
hooks and unrelated startup failures remain independently open; no medium armor
or Fire Siphoner change is made here.

| Artifact | SHA256 |
| --- | --- |
| Author session log228266bytes | 7913f1716520431d112957f43330e318761e7e2241733dc338195bb08eb0fd01 |
| Actual Garrison0.5.5.3 | 6e40723b1347a3d8a3f44c87157c63c25ed350a3cb07607060ebeb3b4f8b567c |
| Actual SDK1.0.0 | fcfdaf11545500048af11db82a815113433ce59beb4edeaf69e8de1661db8471 |
| Actual managed game | bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789 |
| Actual SE2.14.1 | b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780 |
| Current Units (preserved) | eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c |

Official release query17:26:42UTC confirms2.14.1 remains latest stable. Currency
is separate from API/event reachability. Build and promotion repeat it fresh.

## Production path findings

1. **Observed, high confidence:** editor=True, page1/subMode10, shown=True,
   enabled=True. Garrison Click entry → managed-unpaused → begin →
   cursor-not-armed. Begin's disposed/Unity-shell/affordability prechecks pass.
   Result: armed=False/action0; no Garrison native mapper-start callback occurs.
2. **Reproduced observability gap, medium severity:** actual SDK BeginPlacement
   returns silently for IsAvailable=false or destroyed editor/controls. Garrison
   discards its Boolean return and relies on a synchronous event. Startup ready
   does not establish those later call-time gates or active event reachability.
3. **Audited, not assigned cause:** actual mapper87 enum is stone Barracks.
   Actual nonpaused EditorDirector dispatch calls EngineInterface.StartMapperItem
   once, then action5 for every nonnegative result. Native result0 alone cannot
   explain action0. Existing native start87 branch centers an existing Barracks,
   not a proven rejection. No registry/resource rewrite is justified.
4. **Audited, high confidence:** SDK StartMapperHook forwards once and raises
   OnStarted for every returned result, including negative. Later actual Preview,
   Units, Naval and Hospitaller start detours forward mapper/result unchanged.
   SDK SetAvailable is written only at Install/Uninstall; reset-map preserves
   Garrison subscriptions. Current log lacks runtime availability/chain identity.
5. **Unknown live cause:** SDK early gate, detached/inlined chain, observer loss
   or other dispatch failure cannot yet be distinguished. The existing managed
   Paused diagnostic reads the same getter used by EditorDirector, immediately
   before Begin. Its old stage label native-unpaused denotes that managed field
   read, not a mutation or separate native pause call.
6. **Unknown actual loaded binary:** a third-party plugin bundles an older
   Assembly-CSharp copy. It has the same reviewed dispatch logic but another
   MVID. Disk presence does not prove it is loaded. The probe reads actual loaded
   EngineInterface/SDK MVIDs without file I/O or game control.
7. **Consumer guards:** actual installed80 managed modules include two direct
   SDK consumers, Naval and Garrison. Both bind assembly1.0.0.0 and hard GUID,
   with no embedded SDK SHA or SDK-named runtime literals. All original SDK API,
   assembly version and capability constants remain exact. Arbitrary computed
   hashes/external data are not categorically excluded; current consumer bytes
   are pinned in the plan and re-audited before promotion.

Independent read-only mapper audit by`mapper_audit` agrees the observed stage
and rejects assigning a speculative native-cost/registry fix. Independent scope
review by`tab_state_audit` is requested before promotion; source preparation does
not manufacture its verdict.

## Diagnostic correction and regression

Instrument four SDK managed methods, with five private helpers and own64-record
counter and own activation flag. It is inactive until the first explicit mapper87
SDK Begin; ordinary Barracks use beforehand consumes no capacity. The64th record
marks exhaustion, so later absent stages cannot be read as an uneventful call.
Every255 other original methods, original type layouts/resources/refs,
SDK public surfaces and native hooks remain exact. Each old gate/result passes
through unchanged; new subaction diagnostic reads a pinned pure managed getter.
No new sounds, resource bypass, forced cursor or native/global writes.

RED old production SDK lacks boundary/hook/native-result/event traces. GREEN
actual96 before/candidate Begin IL paths preserve original gate calls/native
dispatch/return; UI/native boundaries modeled. Actual CLR production hooks with
stubbed native trampolines preserve6 native start results and48 placement cases,
existing pre/Post/claim behavior and native exception/finally/observer catches.
Actual helper tests64/200 output cap, real loaded metadata, missing/throwing
logging and unchanged gate values.200 actual ordinary Barracks starts and200
committed placements before activation consume zero records; the first explicit
SDK attempt still records availability. Five corrupted scopes are rejected.

Development test failures are retained locally: scanner initially had no installed
BepInEx resolver; a nonexistent R3 property was refused in observer injection.
Corrections use the actual resolver and installed public R3 handler methods.
Neither was an installed runtime failure. An early test compared all field reads
without accounting for the explicitly added subaction read; call-preservation
now compares actual original boundary calls, with that read disclosed separately.

## Acceptance matrix and remaining limits

| Requirement | State / evidence needed |
| --- | --- |
| Button callback and prechecks | Observed pass on rejected0.5.5.3, still preserve. |
| SDK call-time readiness/instance gates | Old RED; new diagnostic offline GREEN, actual author click pending. |
| Actual loaded identity/mapper-hook/native result/event | Probe added; real session trace pending. |
| Correct cursor and committed Garrison prefab | FAILED/unknown cause, not corrected by diagnostics. |
| Ordinary buildings, editor free placement, Skirmish costs | Managed/native code exact; actual coexistence/cost verdict remains open. |
| Elevation/flatten/preview/recruitment/rally/save/crash | No behavior changes; prior work-item acceptance remains unresolved. |
| Shared audio/art/Units/SE preserved | Guarded install inventory/backup and ABI required; bow+10% hurt/dialogue retained. |
| Startup lifecycle/other native hook coexistence | Existing actual setup retained; no live constructor/chain installation in tests. |
| Installation/rollback | Committed export and exact reviewed SDK one-file stage; parent coordinates lock/receipt/rollback. |

Collect the author's existing session with `collect.py` after one Garrison click,
then compare stage chain and exact loaded version/hash; no launch/input/focus.
Missing stages mean unknown/failed coverage. A cursor trace is distinct from
actual placement. Keep original issue OPEN until its cause is corrected and all
in-scope requirements accepted on the exact installed version.
