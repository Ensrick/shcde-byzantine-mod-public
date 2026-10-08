# Fire Siphoner attack reach and between-facing misses

F-04 / F-06 / U-FIR-02. Author, October8: a chosen soldier can fall outside the
fixed cone; a clicked attack faces the enemy but waits for the enemy to approach.
The author specifically asks that these failures be corrected before testing
again. Open / FAILED author review; actual reviewed session version was not
identified by the author. Current installation0.1.54 is captured and reproduces
the cone defect offline. Its earlier successful installation is not acceptance.

## Contract and protected behavior

| Trigger | Required result | Forbidden effect |
|---|---|---|
| Enemy between fixed facings inside7tiles, unobstructed level ground | Nearest-facing flame covers target body | Target-homing stream or a ninth aim direction |
| Explicit AttackUnit order on a farther enemy | Native path to a usable firing position, same order/target retained | Stand still outside effective reach; substitute a player Move command |
| Move/stop/new target/death/recycled ID/load | Existing native commands/identity govern cancellation | Retain an old target in a separate pursuit queue |
| Stock Fire Thrower, multiplayer, missing identity/readiness | Original callbacks forwarded | Shared carrier range table or unrelated troop changes |
| Contact balance/audio |834HP per four40-Hz ticks;90% fire resistance, prior ignition gate | Reintroduced attack sounds; changed DPS |

## Frozen evidence

Read-only collection05:02:42 America/Chicago: `_work/fire-siphoner/incident-range-20261008-r1`.
All five file hashes were stable before/capture/after; existing session header
retained, no restart/input. Installed0.1.54 source2c5b2193; DLL
`ED50256E9AF18923BACC5BC64A9B42744B7F679F80C1556B678382260D6DB503`;
receipt `51AD239203F74A47BA41F042226C16C7263BE5404633E236C65BB58313947426`;
session `20CB9AC2F02C54D7A8162C00C8DBACCBE0743D9891243037A2DBE58D687C03B2`.
Log confirms834HP/4tick startup but does not establish a matching attack-order
session trace. No claim that the author tested a particular source build.

Pinned native game DLL `fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2`.
Offline `.pdata` function-boundary disassembly is preserved under
`_work/fire-siphoner/native-{range,approach,path,table}-audit.txt`.

## Production-path audit and correction

- **High, reproduced geometry defect:** native radius accepts56 fine units in
  every heading, but old radius2+0.25*along misses halfway-facing enemies. At
 22.5degrees and56units, across21.43 exceeds width14.93. Actual captured binary
  RED: `FAIL actual production flame covers a target halfway between facings at native acquisition range`.
  Prior tests sampled enemies directly on the gun axis and11units off centre,
  not every accepted heading. New shared width uses tan22.5 plus nozzle margin
  and a circular range cap. Both actual particle projection and damage call it;
  radial contact rejection prevents a wider cone increasing attack reach.
- **High, audited attack-state inconsistency:** Fire Thrower update170570 uses
  hardcoded11 at171043 during state4, separate from existing target-search and
  distance hooks. Native ordered-search18E9A0 can discard an out-of-radius order
  and fall back to standing/home behavior. Only shortening search radius cannot
  make an explicitly ordered unit approach. Correct ready comparison via a guarded
  context hook171049. Before ordered search, exact live Siphoners with command4,
  matching alive enemy global and distance>7 request native196280 path to a point
  six tiles from target. A positive native plan enters state101; actual idle/firing
  callers check101 before replacing it with aim. Command4 and target fields are
  untouched. Native walking arrival resumes ordinary acquisition/firing. The
  controller retains no target queue across order/save/load changes.
- **Medium, native ABI mismatch:**19B630 returns/tests full EAX in callers;
  old callback declared byte. Use int and return0/1. This is a code-level ABI
  correction, not proof that unspecified upper bits caused the author's symptom.
- **Protected lifecycle:** readiness, singleplayer, carrier/global/alive identity,
  manager, target-global, command and same-player gates remain. Candidate checks
  actual installed GameUnit size/offsets at startup; native byte pins, live entry
  conflict refusal and transaction rollback/detach apply to every added site.
  Native path attempts are bounded to one per source/global per40ticks,64 stored
  globals,12 diagnostic samples. No manual HP writes, player command replacement,
  native-player pointer writes, animation-art changes or custom combat audio.

## Tests and review limits

Actual compiled candidate:4,539 binary/geometry assertions including360 headings
at five distances, range exclusion, rounding margin, changed orders/target
globals/death/same-player and invalid destinations. Actual installed extender
field offsets verified;407 production checks and zero build warnings/errors.
728 unrelated methods/156 layouts are IL-identical; burn hook constructor/detach
and other troop code/assets are preserved. Six pinned native branch cases execute
actual idle/firing callers and ready-radius comparison in Unicorn: successful
request keeps101/order; failed request falls back natively; eight-tile target is
accepted by old11 and rejected by corrected7. Managed callbacks and pathfinding
success are explicitly simulated in this native harness. They do not establish
live hook startup, successful map traversal or live sprite contact.

Self-review: Sol against ENGINEERING_REVIEW and FAILED_CHANGE_REVIEW. Added
native entries/calling convention, exact field offsets, source/target bounds,
rollback/detach, cancellation and other-unit IL were audited. No independent
review is claimed. Native planned-path success is unknown until live testing;
blocked maps correctly remain subject to native pathfinding. High terrain whose
target body is unreachable by any existing pitch bank is outside this flat-ground
cone correction and remains part of broader height QA.

## Deployment / author acceptance

Build only from committed scoped export over actual0.1.54, version0.1.55. Installer
must refuse a changed baseline or running game and retain rollback; exact receipt
and installation state are recorded in `release-receipts/fire-stream-candidate-0.1.55`.
Do not close F-04/F-06/U-FIR-02 on offline results.

Next author checks on the corrected installed version: click an enemy8–10tiles
away and confirm approach/firing; test targets halfway between facings near maximum
range; move/stop and target retreat to verify native order transitions; ordinary
Fire Thrower unchanged. Existing834HP/0.1s Spearman exposure QA remains open.

## Installed receipt

Committed source `634985346ea5935e435f32f9b9bc70440ff44a0b` installed as0.1.55 at `2026-10-08T05:27:47.8813462-05:00`. Installed DLL SHA-256 `B94B1B68C882DC04BDF9395888B731DE457AC9B526DEF7B83C6FC3F68CA2D08E` matches the candidate;407 post-install checks pass. Protected unit assets, plugins and config retained. Rollback: `C:\Users\danjo\source\repos\shcde-byzantine-mod\runtime\units\backups\20261008-052746-fire-stream-incident`. No game launch/input; author live acceptance remains pending. Receipt: `release-receipts/fire-stream-candidate-0.1.55/installed.json`.
