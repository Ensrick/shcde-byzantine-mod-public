# Fire Siphoner: current failure and Claude hand-off

Current review: 2026-10-08, 17:23–17:32 America/Chicago. **FAILED in the current
installed 0.1.58. The 0.1.59 correction is committed/offline-tested, not installed.**
The author reports that the unit is still functionally a Fire Thrower. This
review confirms the first causal failure in that session; it does not claim
the staged correction works in game.

## What is happening

The native carrier is the Arabian grenadier / Fire Thrower. A tagged Siphoner
gets its own body, animations, identity, voice and stats. Its custom attack
requires a separate combat controller to suppress native grenades and apply
stream contact damage. That controller never starts in the captured session.

1. The Script Extender prepares its named movement-planner hook at RVA
   `0x196280` (log line467), then commits211/211 hooks with zero failures
   (line798). Byzantine units0.1.58 loads afterwards (line889).
2. `FireSiphonerRange` still calls `RequireUnchanged(...PlanRva)`. That demands
   the planner's *live* entry match the original unhooked game bytes. The
   required SE hook has already changed those bytes legitimately.
3. At line913, startup throws:
   `Fire Siphoner stream combat unavailable; carrier grenade retained.
   System.InvalidOperationException: Fire Siphoner approach site already changed at 196280`
4. The stack is `RequireUnchanged → Range constructor → Combat constructor →
   UnitsPlugin.Start`. Range is constructed **before** projectile interception
   and the simulation-tick damage driver. The exception prevents both from
   registering. The plugin catches it and explicitly retains native grenades.
5. The independent flame-visual observer remains subscribed. It captures the
   native projectile's Post-release and draws flame sprites even with
   `Combat == null`. Native releases and a first flame appear at1595/1598.
   Those are visual observations, not grenade suppression or direct damage.

Thus the custom appearance can look correct while the underlying attack remains
the native Fire Thrower's. The present blocker is startup coexistence, before
damage tuning, cone coverage or pursuit can be evaluated. SE2.14.1 is already
installed; updating it again is not the identified correction.

## Exact current evidence

| Input | Verified value |
|---|---|
| Units version / source | 0.1.58 / `a37dcd6c88a2afe1173866152df20ea5c165bbfb` |
| Installed at | 2026-10-08T16:10:05.020827-05:00 |
| Units DLL SHA-256 | `C59FF364BA0C1976CB0CBD25B333486BC48637FAC4359B2E215EC652ED55AB82` |
| SE version / SHA-256 | 2.14.1.0 / `B170F163E69F7E8F64BDA5874D282F4EB5AE5D9D1852E985ED6BEF194C80D780` |
| Captured session-log SHA-256 | `54167EC4E0DBBD029FFD3E8C60B2A34F7E8EDE587BE57FF282CC85E137CDB5C1` |
| Session log modified | 2026-10-08T17:20:01.8527716-05:00 |
| Read-only startup gate | Exit1; plugin/version match; terminal error; all four capabilities false; visualWithoutCombat=true |

Local raw capture: `_work/fire-siphoner/current-handoff-20261008-172336/`.
Independent installed-DLL decompilation and readback:
`_work/fire-siphoner/current-handoff-audit/`. Before/after/copy hashes were stable.
Raw files remain local. [Sanitized evidence](review-evidence/fire-current-0.1.58/current-failure.json)
records the hashes, source locations and scope of the conclusion. No game launch,
desktop input, code change or installation was performed in this review.

The retained deployed source is in
`D:/CodexArtReviews/sentinel_game_ready_r78/build_a37dcd6c88a2/src`.
Range line67 contains the fatal guard; Combat line58 constructs Range before
subscriptions; UnitsPlugin lines223/240/243 show separate visual initialization,
combat construction and fallback. Installed IL independently corroborates it.
R77 and R78 Range files are identical, SHA-256
`9E3062977C1710A48E4BC7AB3EE3E4D94D8D7114C21F6C1839C22AC3D3961791`.
The installed class list has no `FireSiphonerPlanner`.

Do not use checkout `info.json` (0.1.50) or the historical
`installed.json.fireStreamIncident` (0.1.55) as the current DLL's identity.
Use actual live bytes, live info, top-level receipt and its frozen source.

## What Sol completed, and the delivery failure

The initial dependency/ABI failures described by `AUDIT_2026-10-08.md` were
addressed in earlier releases. They were followed by this planner ownership
error: an expected dependency hook was treated as an incompatible foreign
patch. Older isolated guards/geometry checks did not exercise the actual
startup composition with SE hooks present; ABI success did not prove activation.

Sol then implemented a correction and startup-composition tests. It remained
an offline diagnostic because a real-install build saw changing inputs while
the author tested, and the staged dependency update was not yet authorized.
That historical blocker is now superseded: the Sentinel chat installed official
SE2.14.1 and units0.1.58. The latter deliberately retained unrelated .57 logic,
including the failed Siphoner startup. It did not include Sol's .59 correction.

Sol did not complete a fresh rebase, guarded install and installed-session
verification. The author therefore has not received a working flamethrower
implementation. More offline passes on the old candidate do not change that.

## Reusable correction, with limits

Read [FIRE_PLANNER_REPAIR_2026-10-08.md](FIRE_PLANNER_REPAIR_2026-10-08.md).
Production correction is only `FireSiphonerRange.cs` plus new
`FireSiphonerPlanner.cs`; principal commit40426427fe, final scope commit
`d2d7c7ca7dd54fceedb923e7cb6b59e599c4a90d`.

It uses the public named
`BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl`, preserves its signed
Int64 return and Pre/Original/Post callbacks, and rejects redirected/skipped
requests before rechecking identity/order/path/capability. It removes only the
inappropriate pristine-live guard for the dependency-owned planner. Native
disk/layout pins and our four exclusive live-site guards remain.

The committed .59 diagnostic DLL is
`9266DB2B0CE0952CE3447949AFFDA2A57893125FA2664249C89AC71CEF187136`.
Plan: `_work/fire-siphoner/f07-committed-diagnostic-plan.json`.
**Do not install it:** `promotable=false`, `offlineDependencyDiagnostic=true`,
and its baseline is obsolete0.1.57. [Committed checks](review-evidence/fire-planner-0.1.59/committed-checks.json)
and independent reviews bind that old candidate only.

118 compiled production-composition cases exercised real SE wrappers/events,
grenade22/24 suppression, planner callbacks, resets and cleanup. World/unit/map
state and selected native callees were synthetic; these tests did not execute
full Unity startup, actual map traversal or visible gameplay. The independent
native review was technical approval, not author acceptance. Other receipt,
scope and installer tests are detailed in the repair document.

## Next work for Claude

1. Read root AGENTS, FAILED_CHANGE_REVIEW, ENGINEERING_REVIEW,
   DEPENDENCY_MAINTENANCE, FIRE_RELEASE_QA and this hand-off. Inspect current
   installation/claims again; a concurrent Vanguard release is planned. Claim
   scoped ownership in WORK_LOG before edits. Do not launch/control the game.
2. Rebase the two production files onto the **then-current installed frozen
   source**, preserving Sentinel R78, Claude's ABI repairs and every unrelated
   unit/companion/art/voice/config change. Never build the entire dirty checkout.
   Update and commit `fire-stream-incident-release.json` baseline/version/hash.
   Coordinate the release number; .59 was reserved, Vanguard is considering.60.
3. Re-run the failed current baseline through the production startup fixture;
   it must reproduce the planner conflict. Run the candidate from a committed
   export on fresh actual dependencies with required scenario receipts and a
   new exact-candidate independent review. Carry the public wrapper and its
   full return type; do not merely delete all hook guards or call Original.
4. The special scope exception allows only the pinned .57 SE2.14.0→2.14.1
   reference transition. Current .58 already references2.14.1; use exact
   reference preservation. Do not loosen the validator to accept unrelated
   deltas. Review receipt-helper/installer Git canonical newline handling too.
5. Fresh non-diagnostic build:
   `runtime/units/build_fire_stream_incident.ps1 -SourceCommit <commit>`.
   Fresh guarded install:
   `runtime/units/install_fire_stream_incident.ps1 -PlanPath <fresh-plan>`.
   Existing authorization covers the repair; shared lock, closed game, exact
   baseline, rollback, journal and whole-install ABI remain required. If another
   release lands before installation, rebase rather than bypassing a refusal.
6. Verify actual installed bytes/receipt, then let the author launch. Read that
   session using `checks/fire_session_gate.py` for startup, release, contact and
   approach. Startup must show `Fire Siphoner combat ready: exact-tag grenades
   suppressed`; no terminal fallback is acceptable. A visual armed log is
   insufficient. Direct `hp_removed` must occur without ground fire. A path
   request is insufficient to prove the unit actually approaches and fires.

Keep F-04/05/06/07 and U-FIR-02 open until applicable author verdicts. Check
between-facing coverage, distant ordered approach, continuous contact damage
(roughly1.2s Spearman kill), cancellation, ordinary Fire Thrower isolation,
save/load and90% fire resistance. Fixed eight-facing aim must not home toward
the target. Ground ignition and stream damage are separate. Preserve the
existing approved art and withdrawn custom attack-SFX removal.

## Paste-ready prompt

Take over the Fire Siphoner repair in this repository. Read
`runtime/units/CLAUDE_FIRE_SIPHONER_HANDOFF_2026-10-08.md` first. Current0.1.58
fails startup at planner0x196280 after SE's expected hook; native grenades remain
while the independent flame visual runs. The corrected named Int64 planner is
committed but only staged against obsolete.57. Rebase the scoped correction on
the latest actual installed source, preserve concurrent releases, complete the
fresh committed build/review/guarded install, and prove activation from the
author's next session before requesting gameplay QA. Never launch the game,
control the desktop or restore withdrawn Siphoner attack sounds. Report
installed proof and remaining live verification separately.
