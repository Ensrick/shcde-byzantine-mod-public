# Fire Siphoner still uses native grenades after the ABI repair

| Field | Current evidence |
| --- | --- |
| Issue | F-07 / U-FIR-02; F-04/F-05/F-06 behavioral review remains blocked |
| State | Observed in current session, reproduced from installed0.1.57; audit complete, gameplay correction unimplemented |
| Reviewer | Sol (ChatGPT Codex), with independent read-only reviews by `current_fire_startup` and `current_dependency_review`, October8,2026 |
| Root-cause confidence | High: current session, installed-binary decompilation, actual guard reproduction and both independent reviews agree |
| Starting audit | [Claude's audit](../../AUDIT_2026-10-08.md), especially D1–D7, G1–G5,3.5 and3.6 |
| Related incident | [SE2.14 ABI break and repair](2026-10-08_SE_2.14_ABI_BREAK.md) |
| Author report | “why the fire siphoner still behaves like a fire thrower in-game” |
| Installation | ByzantineUnits0.1.57, SE2.14.0, BepInEx5.4.23.5; this audit made no game-install/environment changes |

## Explanation

The current Fire Siphoner combat backend never finishes initialization. It
requires the native movement-planner entry at RVA `0x196280` to equal untouched
disk bytes. SE deliberately hooks that entry before our plugin starts. Our
guard rejects that expected hook and throws. Construction stops before the
projectile-interception subscriptions and simulation-tick damage driver are
registered. `UnitsPlugin.Start` catches the exception and explicitly retains
the underlying Fire Thrower's grenades.

The custom body and flame visual observer initialize separately, earlier.
They continue to decorate native grenade releases with flame sprites. This
explains the combination the author sees: custom Siphoner appearance, carrier
Fire Thrower attacks and no active direct-contact stream damage backend.

This is the same F-07 mechanism previously identified, verified again against
the CURRENT binary and session. It remained unfixed. The ABI repair did not
change this mechanism. Its intended scope was restoring binary binding and
preserving other gameplay; .57's changelog explicitly says that it includes no
Fire Siphoner gameplay correction.

## What I got wrong

My earlier audit identified the fatal guard in .55 but did not implement its
repair. I then updated SE without checking compatibility of all its consumers,
introducing the separate seven-plugin ABI break that Claude had to repair.
Preservation hashes proved that plugin files stayed unchanged; those unchanged
plugins depended on the old fork's missing APIs and changed field signatures.
An authentic/current dependency was not a compatible assembled installation.

The previous response explicitly left gameplay correction pending, but that
did not resolve the author's requested unit. Another round of dependency
checks or flame tuning cannot repair a constructor that never completes. The
next correction must target this confirmed activation failure, rather than
claim another audit or ABI PASS as a working flamethrower.

Claude's audit and repairs materially improve the shared install: compatibility
gates, dependent transactions, SDK extraction, installation locking/journaling
and independent link checks. Current evidence supports restored binding. This
follow-up does not reinterpret binding success as whole-unit acceptance.

## Requirements under review

The prototype's mechanics may change. This review tests unintended capability
loss against the current experimental intent, not an imagined final design.

| Requirement | Current observation |
| --- | --- |
| Tagged Siphoner replaces native grenade releases with a continuous eight-facing flame attack | FAIL: native releases observed; combat constructor throws |
| Direct cone damage is active, separately from ground fire | Driver not registered; balance cannot be evaluated in this session |
| Ordered approach and effective reach work | Range/controller initialization fails; movement QA blocked |
| Ordinary Fire Throwers retain native attacks | Protected behavior must be included in the correction tests; no gameplay change made here |
| Custom body, animation and identity remain available | Observed: exact tagged global24809 draws custom body and cosmetic flames |
| Withdrawn custom attack-SFX remain absent | No audio implementation changed by this audit |
| Other installed plugins bind after Claude's repair | PASS for managed links:23 assemblies; native/shared-site warnings remain |
| Map unload/save-load, recycled identities and multiplayer isolation | Pending corrected-controller validation; no new acceptance established |
| Capacity limits and partial-initialization cleanup | Pending corrected-controller validation; fixture does not execute complete setup/cleanup |

## Frozen current evidence

Raw log, binaries, config, receipt, journal, audit and six relevant frozen build
sources were copied to ignored `_work/fire-siphoner/post-abi-review-20261008-r1/`.
Collection at09:19 Chicago used before/captured/after hashes. All17 collected
files were stable. Personal paths in raw receipt/log/source remain local.
Sanitized evidence is in
`runtime/units/review-evidence/fire-post-abi-0.1.57/`.

| Artifact | SHA-256 |
| --- | --- |
| Current session log | `CDC3D944296E06995C3B528A82ADF758C2EB177679AA9453542E494C75379BD5` |
| Installed ByzantineUnits0.1.57 | `887916911C05929675F862448EAD6A949C80DBCEB742CB777193DE4FA6A9E8EC` |
| Installed SE2.14.0 | `EF943914B24CF1EEC313FF427E9F34F7CBE8711D1437BC106AB853E4638DEA9B` |
| Installed BepInEx5.4.23.5 | `8255B28902886085C578B9E427D3073C97002DB85176D2090CDEDA90EF14CE70` |

The .57 receipt records source `d270e0d7ae0574f721da9e444e07f0ef2e12d0b8`
and says unrelated Fire Siphoner behavior was preserved. Its frozen build
sources and decompiled installed DLL retain the guard and ordering below.
Working `UnitsPlugin.Version` is older, so it was not used as installation
identity. The authoritative current identity is the captured DLL plus the
actual session's load record and installation journal.

| Captured session line | Meaning |
| --- | --- |
|449| SE prepares `c_game_unit_issueorder_movehere_hook` at `0x7FF87AF66280` |
|744| SE commits193/193 hooks |
|798| ABI guard: all23 plugin assemblies link against SE2.14 |
|834| Loads ByzantineUnits0.1.57 |
|838| Fire Siphoner atlas verified |
|853| Independent visual observer armed |
|858–862| Combat unavailable; `RequireUnchanged` rejects196280; stack passes through Range, Combat and Start |
|2159–2162| Exact Fire Siphoner global24809 placed; custom body displayed over carrier |
|2165–2166,2170| Native release captured, cosmetic stream drawn, then second native release |

Master/unit/FlamePreview are enabled. Config, art and exact identity successfully
reach the visual observer; they are not the initiating failure observed here.

## Production path and reproduction

The frozen .57 source confirms these locations:

1. `UnitsPlugin.cs:223` initializes `FireSiphonerFlames` before combat.
2. `FireSiphonerCombat.cs:58` constructs `FireSiphonerRange` before line59's
   projectile subscription and before the tick driver is attached.
3. `FireSiphonerRange.cs:67` calls `RequireUnchanged` for PlanRva. Lines102–106
   compare16 live bytes against the mapped disk image and throw on difference.
4. `UnitsPlugin.cs:240–243` catches failed combat construction; the assignment
   to `siphonFlames.Combat` never completes.
5. `FireSiphonerFlames.cs:95–107` observes native Post-release events and emits
   visual flames independently.
6. `UnitCatalog.cs:179–181` defines the native carrier as FireThrower.

The actual installed .57 private guard was executed offline, pinned by version
and full DLL hash. Five cases passed: three pristine entries accepted, a
representative E9 planner detour rejected with the exact captured failure
reason, and restoration accepted. This reproduces the failure; it is not a
corrected startup GREEN. Allocated mapped memory is the fixture boundary. The
real SE detour, full constructors and native planner were not executed by that
fixture. Evidence for the actual hook and constructor failure comes from the
real session and installed dependency/binary reviews.

The existing read-only session gate on the CURRENT captured log/DLL exits1:
`gatePassed=false`, correct version/hash, startup/release/contact/approach all
unobserved, one terminal runtime error and `visualWithoutCombat=true`.
That is an expected RED result, not an unexplained tooling failure.

Fresh `AbiCheck --game <game> --native` reports:
`PASS:23 assemblies link against SE2.14.0.0;5 warnings.` One warning names
`FireSiphonerRange.PlanRva` overlapping the SE hook at196280. Another names the
callable ignition entry at9C120. This proves linkability and inventories shared
sites; it cannot prove the feature's constructors or callbacks activate.

## Findings and next correction

| Severity | Finding | Disposition |
| --- | --- | --- |
| P1 | Expected SE-owned callable planner misclassified as an exclusively owned pristine site | Confirmed root cause; F-07 remains open and owner is Sol |
| P1 | Core projectile suppression/damage initialization is coupled to failing range startup | Preserve cleanup, but review capability boundaries so approach failure cannot silently redefine the unit's weapon |
| P1 | Known F-07 stayed unfixed across the ABI repair and subsequent unit release | A scope-preserving release is not a Fire correction; require named current feature evidence before requesting further flame tests |
| P1, historical | My SE-only update broke consumers despite checksum/preservation PASS | Claude repaired this; future shared-stack changes use his preflight gate, dependent transaction and lock/journal |
| P2 | Cosmetic flames remain after combat fails | Explicit degraded state must remain observable; visual evidence cannot clear combat gates |
| P2 | Existing shared-site warnings permit overall ABI PASS | Each feature must disposition its shared sites and prove forwarding/activation; existing warning is not an ownership approval |

The repair must distinguish a function we **call** from a site we **patch**.
Use the verified SE-owned movement route or a reviewed callable entry with its
actual ABI/event forwarding. Keep pristine-byte rejection for genuinely
exclusive patch sites and reject unknown incompatible routes. Do not remove
all guards or register attack callbacks ahead of a controller that can fail.
The exact route and cleanup must be reviewed on SE2.14, including ignition's
shared callable route; no blanket collision waiver is justified.

Independent review found a concrete named route on installed SE2.14:
`SHCDESE.Detours.BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl`
is public, takes `NativePointer<GameUnitManager>,int source,int x,int y,int flags`
and returns `Int64`. `GameUnitManagerAPI.Instance.GetUnitManager()` supplies
the public typed manager. Its body forwards Pre, Original and Post. A narrow
typed adapter can use it, require the named hook's installed state and correct
manager identity, and retain the success result. `MoveToTile` returns void and
cannot directly replace the current `planned>0` decision. The current raw
`PlanDelegate` returns int; replacing it also avoids relying on an accidental
match to the wrapper's64-bit return. This route is identified, not implemented
or end-to-end tested by this audit.

Ignition's9C120 overlap is different: our combat code binds a callable entry,
not a new patch there. Installed SE's internal wrapper has the same six-int
arguments/int return and forwards fire-spawn Pre/Original/Post. The warning
there is not evidence of a second fatal guard. Its chaining still needs a
contract test, or a named SDK adapter with explicit reflection-contract coverage.

## Instrumentation for the next corrected candidate

Preserve the author's session before another launch overwrites it. Require the
new candidate's version/hash, then inspect these distinct observations:

| Trace | Interpretation |
| --- | --- |
| `Fire Siphoner stream combat unavailable; carrier grenade retained` | Terminal startup failure; stop behavioral comparisons and preserve evidence |
| `Fire Siphoner combat ready: exact-tag grenades suppressed` | Startup capability only; still require actual release/contact observations |
| `Fire Siphoner: grenade replaced by stream for global ...` | Registered projectile route suppressed a tagged carrier shot |
| `fire_contact ... hp_removed=...` with positive value | Direct-contact damage observed; ground-fire damage is insufficient |
| `fire_approach ... native_plan=... command_preserved=4` with positive plan | Path requested while retaining attack order; map traversal still needs author review |
| `native release captured` / `first native 2D stream drawn` | Cosmetic observations; these cannot establish suppression/damage |

Use the read-only `runtime/units/checks/fire_session_gate.py` commands in
[Fire release QA](../../runtime/units/FIRE_RELEASE_QA.md), separately with
`--require startup`, `release`, `contact`, and `approach`. Missing evidence is
unknown/FAIL, not a capability PASS. The current captured .57 session correctly
fails startup; do not request another test of these same failed bytes.

Required before installing a correction:

1. Preserve this RED baseline and test the corrected production composition
   with the required SE hooks present. Reject unknown hooks and partial setup;
   prove subscription/tick-driver activation and complete cleanup.
2. Exercise the actual registered projectile route: both carrier projectile
   types, tagged/stock identities, dead/reused IDs, missing visuals, capacity,
   multiplayer and cancellation. Require suppression plus stream creation.
3. Prove direct-contact damage separately from ground fire, and approach
   separately from stream activation. Keep map traversal and visual acceptance
   as the author's tests; do not infer them from a fake native callee.
4. Independently review native ABI, ownership and forwarding. Build a uniquely
   versioned committed scoped candidate against the actual maintained stack.
   Under the install lock, verify current baseline, candidate and whole-install
   AbiCheck, preserve other plugins/config/assets, and write rollback/receipt.
5. After the author's launch, collect logs without game input. Require current
   startup, grenade-replacement and positive contact evidence before balance
   comparisons. No repeat test of this unchanged failed build is requested.

## Audit outcome and hand-off

The cause is known and reproduced; another speculative audit is unnecessary
to identify it. Both independent reviewers agree. This audit changes only
evidence, the offline reproducer and owned records. No Fire Siphoner correction
has been built or installed here. The game install, dependency stack and
Claude's repairs remain unchanged. A native-route correction still needs its
own reviewed implementation and production-composition tests before deployment.

Existing procedures: [Fire release QA](../../runtime/units/FIRE_RELEASE_QA.md),
[dependency maintenance](../../DEPENDENCY_MAINTENANCE.md) and
[failed-change review](../../FAILED_CHANGE_REVIEW.md).
