# Vanguard relaxed-idle clips: slot layout

This is the contract between three parties:

- the clip animation (hoplite-actions);
- the Vanguard atlas build (carrier-measure);
- the plugin that plays the clips (ByzantineUnits from 0.1.21, `src/RelaxedIdle.cs`, slots in
  `src/UnitCatalog.cs`).

Status: offline-checked only. Nothing here has been seen in game, and 0.1.21 is not installed.

## What the author asked for

"For the relaxed idles when he has no javelins have him resting with the sword pointed down at his
side occasionally looking at it, and taking a practice swing. When he has his javelins have him do a
little spin of the javelins in relaxed stance." (the author, relayed by the lead, 2026-09-27)

So there are three clips: the **javelin spin** for the javelin kit, and **glance at the sword** and
**practice swing** for the sword kit.

## When a clip plays

- **Only in the relaxed idle**, AI state 11: no enemy within 400. There the Skirmisher carrier always
  plays idle loop B: phases 17-32, 5 updates each, so 2 s per pass, ending on its own first pose
  ([CARRIER_SKIRMISHER.md](../../art/hoplite/CARRIER_SKIRMISHER.md), "Idle (states 8 and 11)").
  A clip never plays in the alert idle (8), the celebrate (7) or any other state.
- **Loop B belongs to the relaxed idle only (from 0.1.22).** Natively the alert idle plays loop B
  for even unit indices (CARRIER_SKIRMISHER.md, "Which loop plays"). For tagged Vanguards the plugin
  draws loop A instead in state 8, in both kits (`src/SlotRemap.cs`). So loop B, and every clip, is
  seen only when the unit is relaxed. That lets loop B be a truly relaxed posture, with the sword
  pointed down or the javelin lowered, while alert Vanguards stand on guard.
- **The kit follows the idle block the game asks for.**
  - Javelin kit: while a javelin is in hand (slots 984-1239, cooldown 0).
  - Sword kit: while the cooldown runs (slots 1240-1495).
  - The carrier has no javelin count, only a 10 s cooldown after each throw. So today the sword-kit
    clips can show only in those 10 s. Our own javelin count, or a hold-fire command, would keep the
    sword kit up for longer.
- **How often:** each unit waits 3-8 passes of loop B (6-16 s at normal speed), then plays one clip of
  its kit at loop B's seam (the frame for phase 17). The sword kit picks the glance or the swing.
  - The waits and the picks come from the unit's global ID, so units that stop together soon drift
    apart.
  - Nothing is saved. After a load, each unit's clock starts again.
- **Stopping:** anything else stops a clip at once and the native idle carries on. That includes the
  unit turning alert, its kit changing, or it moving off.

## Timing

A clip shows one phase per native idle step: 5 updates, 0.125 s at normal speed (40 updates per
second). So 16 phases take 2.0 s, 24 phases 3.0 s and 32 phases 4.0 s. Game speed scales a clip the
same way it scales the native idle.

## Splice rule (for the animation)

- **Phase 1 is loop B's first pose.** It must be the same pose as the kit's idle phase 17 in the same
  facing, because the plugin draws it in place of that frame. In the Vanguard atlas that frame is at
  slots 1112-1119 in the javelin kit and 1368-1375 in the sword kit.
- **The last phase, N, is loop B's first pose again.** When N is not 16 or 32, the plugin holds phase N
  until loop B's next seam (up to 1.9 s of standing still), and then loop B carries on from phase 17.
- **Length:** N is 16-32 phases.
- **Feet:** they stay planted on the idle's ground point (the pivot), as in loop B.
- **Facings:** all 8, in the carrier's order: 0 right-back, 1 right, 2 right-front, 3 front,
  4 left-front, 5 left, 6 left-back, 7 back (CARRIER_SKIRMISHER.md, "How a slot is chosen").
- **Frames:** primary frames only, with no `x` in-betweens.
- **If the rest pose itself changes:** hoplite-actions is making loop B a truly relaxed posture,
  with the sword pointed down and the javelin lowered. That changes loop B's first pose (slots
  1112-1119 and 1368-1375), and the clips must then start and end on the new pose. Loop A (984-1111,
  1240-1367) stays the on-guard idle for the alert state and the celebrate.

## Slot layout

Each clip owns a whole 32-phase, 8-facing block above the Skirmisher's last slot, 2427:

| Clip | Kit | Block | Slot of phase p (1-32), facing f (0-7) |
|---|---|---|---|
| javelin spin | javelin (idle 984-1239) | 2428-2683 | 2428 + 8 x (p - 1) + f |
| glance at the sword | sword (idle 1240-1495) | 2684-2939 | 2684 + 8 x (p - 1) + f |
| practice swing | sword (idle 1240-1495) | 2940-3195 | 2940 + 8 x (p - 1) + f |

A clip of N phases fills the first 8 x N slots of its block and leaves the rest out. For example, a
24-phase spin fills 2428-2619.

## Rules for the atlas (for the build)

- **Where:** the clips go in the Vanguard's own atlas, `identity_units/Vanguard/body_skirmisher`. Each
  frame is an ordinary frames.tsv row (alt 0), counted in the manifest's "normal", with the same schema
  and page rules as today.
- **Completeness:** a clip may be absent. A clip that is present must be whole: phases 1-N in all
  8 facings, N 16-32, and nothing after N.
  - The offline checks fail an incomplete clip, so install.ps1 refuses that build.
  - The plugin also turns an incomplete clip off at load and keeps loop B.
- **Range:** nothing above slot 3195. No other unit may use slots above its carrier's.
- **Keep them out of `units/Vanguard`:** ByzantinePreview loads that older atlas, and its loader stops
  at slot 2427 (runtime/preview/src/PreviewCatalog.cs:61-62, FrameTable.cs:56-57).
- **Version gate:** ByzantineUnits 0.1.20 and older reject the whole Vanguard atlas when it holds any
  slot above 2427 ("slot N is outside 0-2427"), and the Vanguard then falls back to stock art. So
  clip frames must not reach the atlas that a 0.1.20 build or the dev.2 release uses until the lead
  says a 0.1.21 or later build ships with it. Until then, build them into a separate folder.

## What the offline checks prove

Run with `dotnet checks\bin\Release\net9.0\UnitsChecks.dll <game> <units> <art> source`:

- The layout above: three contiguous 256-slot blocks from 2428. The Vanguard's highest art slot is
  3195, and every other unit keeps its carrier's.
- The schedule, simulated over 80 units and 300 passes:
  - clips start only on loop B's seam with their phase 1;
  - they play their phases in order, hold the last one until the next seam, then give way to loop B;
  - they come 3-8 passes apart, in the right kit and in the facing the game asks for;
  - units that relax together start on different passes.
- Stopping and fallback: alert, celebrate, a kit change or another request stops a clip, while the
  one update a unit spends deciding in state 0 does not. A kit without clips keeps loop B.
- The alert idle (0.1.22): in state 8 every loop B request of either kit draws loop A, also through
  state 0, and nothing else moves. A relaxed unit that turns alert on the same image (an even-index
  unit) goes from loop B or a clip to loop A, and back, through the per-frame re-check.
- The atlas: each clip is reported as absent, whole (with its phase count) or incomplete (a failure),
  and a slot above 3195 fails the atlas. These were tried on synthetic atlases in a scratch folder.

## What confirms it in game (after an install)

In `BepInEx\LogOutput.log`:

- **At startup**, for example: "Vanguard relaxed idle clips: javelin spin 24 phases; glance at the
  sword not in the atlas; practice swing not in the atlas. Each plays now and then in the relaxed
  idle (AI state 11) of its kit."
- **The first time each clip plays:** "Vanguard: first relaxed idle clip 'javelin spin' drawn over
  body_skirmisher slot 1112 from our slots 2428-2683; later ones are not logged."
