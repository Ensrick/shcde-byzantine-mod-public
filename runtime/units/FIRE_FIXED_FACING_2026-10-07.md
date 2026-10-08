# F-04 / F-05: fixed gun direction and direct lethality

**FAILED author live review of installed 0.1.52. Correction pending author QA.**

Author: “The attack animation doesn't follow the way his gun is pointing. He can
only have 8 directions, that part was better before … it seems to home in on one
target and try to follow them even though he can't change the angle. The damage
he's doing is too weak too. It should fry a slave in like less than a second.”

## Evidence preserved before correction

Read-only capture at 19:30:24 America/Chicago; all five files had identical
before/captured/after hashes. No launch, input or process attachment. Local raw
files: `_work/fire-siphoner/incident-20261007-fixed-facing-r1`.

| Evidence | SHA256 |
|---|---|
| Installed 0.1.52 DLL | C2600B80C907E767D90247E2298C6AA96E6C81987CDC572D1DA202683C81DC28 |
| Session log, includes 0.1.52 header | 0A2C00BD10B0607B8FDE93004BE7699A7AEF5A54EE715229B384050E9F5D3609 |
| Installation receipt | 0F4B3BD6258514E78CEACA9C03B30983C6816A4D4C63AE804C7CAB950FB77A33 |
| Config | A088CDCBB68AACE5E2F02B922817A51D106B53166EAD7B5C2C4242FBC9E996A7 |

Observed contacts: native type 71 (Slave), owner 2, health **6000→5925**, requested
75, native burn route `exact`, actual HP removed75. Both selected and incidental
victims appear; the AoE loop really reached multiple enemies. This is evidence
of direct HP damage, but also confirms the author's weak-damage report: 500 HP/s
takes about 12 seconds to kill this Slave without ground fire.

## Findings and superseded policy

- High/confident aiming regression: Draw used a target-converging Endpoint while
  KeepFiring updated the continuous target ray each tick. The sprite only has
  eight facings and three pitch banks. Prior tests explicitly certified arbitrary
  target convergence, which was the wrong behavior. User now rejects this policy.
- High/confident damage mismatch: native contacts removed the configured 75;
  there is no need to invent a missing-damage route to explain this log. The
  requested lethality requires a larger direct amount.
- Offline harness gap discovered: native Slave fire death uses animation2 via
  the switch at RVA0x192635, while type46 uses0x10045. The old generic-death
  assertion could not certify type71. Pinned switch bytes and isolated native
  execution now verify the Slave's own death handling without changing runtime.

The old 0.1.51/52 records are historical; exact continuous target-steering and
the 75-per-pulse balance are superseded, not accepted.

## Correction and acceptance matrix

| Requirement | Implementation / review boundary |
|---|---|
| Flame follows the gun, no homing | Draw uses the exact displayed socket axis; projected grid determines length only. Remove the target-converging Endpoint method. |
| Damage follows the eight-facing gun | OnRelease and KeepFiring select the native facing via SetGunAim; pitch is the same low/middle/high bank used by UnitPlacement. Target movement validates acquisition/LOS, never continuously steers the fan. |
| Widening AoE remains | Same 0.5-to-4-tile width rule, seven-tile reach, every eligible unit checked; individual victim LOS, travelling front/tail and height bounds retained. |
| Slave fries in under a second | 3000 raw HP each six ticks (20,000 raw HP/s): observed 6000HP Slave dies in two pulses. At maximum range front arrives at tick30, second contact at tick36:0.9s after release, absent obstruction/resistance/interruption. |
| Keep existing protected behavior | 90% Siphoner resistance, Icon aura, ignition policy, native HP/death/attribution, cancellation, caps, map reset, other units and removed custom attack sounds retained. |
| Live acceptance | Author checks visible gun alignment, all facings/pitch banks, moving-target cone misses/hits, multi-enemy direct HP loss and Slave death before ground fire. Still pending. |

## Reproduction and checks

Before production edits, the actual captured 0.1.52 DLL fails the new regression:
`FAIL actual Draw must not converge on a moving target independently of gun
direction`. The log independently proves 75HP contacts and 6000HP Slave health.

Current checks inspect actual compiled Draw/OnRelease/KeepFiring/SetGunAim calls,
real embedded sockets for held phases20/21 across eight facings/three banks,
direction/projection agreement, widening cone/occlusion bounds, invalid vectors,
actual damage constant, immutable identity/token handoff and withdrawn audio.
Obsolete arbitrary-target Endpoint tests are removed rather than counted as
proof of the new behavior. All current source gates rerun from committed export.

Native harness:15 isolated cases, including first and lethal3000HP Slave pulses,
native fire-death selection, resistance/aura and native protected records. The
managed hook is simulated in Unicorn; real game behavior is not certified.
The runtime still invokes the same pinned native burn routine, with no new HP
write or detour. Self-audit by Sol against ENGINEERING_REVIEW/FAILED_CHANGE_REVIEW:
no new ABI, save layout or identity risk; existing hold/cleanup writes unchanged.
This is a self-review, not an independent review or author acceptance.

## Deployment and observation

Candidate0.1.53 is built only over the exact installed0.1.52 snapshot, preserving
Sentinel R70/Garrison and all unrelated methods/layouts. Require a closed game;
replace only DLL/info with protected-file hashes, rollback and final installed
checks. Final evidence: `release-receipts/fire-stream-candidate-0.1.53/checks.json`.

Existing bounded contact/target/stop diagnostics retained. `fire_visual` now
states `fixed_gun_axis=true`; first eight draws report radius/reach. Contact
samples report requested3000, actual HP loss, identity and native resistance
route, first16 distinct pairs only. No extra per-hit logging/audio.

Pixels near the displayed nozzle versus the native collision origin, edge
overhang at walls, rotated maps and moving targets need author live review.
Acquisition windup precedes release; the0.9s bound counts from release and assumes
the Slave stays inside the cone. Modifiers/custom HP can change actual lethality.

## Installed correction

Committed source `2e5aa0ee0f` rebuilt with **558** current regression assertions,
**404** production checks and preservation of739 unrelated methods/158 layouts;
the obsolete target-steering assertions were deliberately retired. Native
harness15 cases passed. **0.1.53 installed at19:41:33 America/Chicago**, then all
404 installed checks passed. DLL:
`9FFA80BD6C8EFD843AAC2E9C2F0A4EA22E56E11A63CFA803A494EC7FA1F91DD7`.
Backup: `backups/20261007-194133-fire-stream-incident`. Installer verified all
other troop assets/plugins/config unchanged; no game launch/input. Later releases
must rebase on this exact installed snapshot to avoid discarding the correction.
State: **INSTALLED / AUTHOR CORRECTED LIVE QA PENDING**. F-04/F-05 remain open.
