# Vanguard relaxed-idle clips: slot layout

This is the contract between three parties:

- the clip animation (hoplite-actions);
- the Vanguard atlas build (carrier-measure);
- the plugin that plays the clips (ByzantineUnits from 0.1.21, `src/RelaxedIdle.cs`, slots in
  `src/UnitCatalog.cs`; the seam rules below are from 0.1.23).

Status: offline-checked only. Nothing here has been seen in game, and none of 0.1.21-0.1.23 is
installed.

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
  seen only when the unit is relaxed. That lets loop B be a truly relaxed posture (hoplite-actions,
  abe580f: the ready javelin upright at his side, the sword pointed down at his side), while alert
  Vanguards stand on guard.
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
second). So a 16-phase clip takes 2.0 s and a 32-phase clip 4.0 s. Game speed scales a clip the same
way it scales the native idle.

**The end-of-pass frame.**
- Natively, every pass of an idle loop ends with one update (25 ms) of phase 1, which is loop A's
  first frame. The loop tables (RVA 0x3210B0 and 0x3210D8, read from the installed CrusaderDE.dll)
  are 1-16 and 17-32, each followed by 0. At the 0 the handler draws image facing + 0x3D9
  (SkirmisherUpdate case 11, DEC:213022).
- Between two relaxed passes that update would flash the on-guard pose. So in state 11 the plugin
  draws loop B's first pose there instead, or keeps a playing clip's current phase on show.
- A clip's phase at a pass end therefore shows for 6 updates instead of 5, as loop B's own phase 32
  does.

## Splice rule (for the animation)

This is hoplite-actions' rule (abe580f), adopted in 0.1.23. It shows no frame twice and holds
nothing at either seam.

- **Length:** N is exactly **16 or 32** phases, one or two whole passes of loop B. Other lengths are
  off: the checks fail them and the plugin does not play them.
- **Phase 1 is loop B's first pose.** It must be the same pose as the kit's idle phase 17 in the same
  facing, because the plugin draws it in place of that frame, right after loop B's phase 32. In the
  Vanguard atlas that frame is at slots 1112-1119 in the javelin kit and 1368-1375 in the sword kit.
- **The last phase, N, leads into loop B's first pose** the way loop B's own phase 32 does. The first
  pose itself is not one of the clip's phases: loop B's phase 17 follows the clip and draws it.
  hoplite-actions' closing frames (17 in the spin, 33 in the glance and the swing) are for review
  only and are not packed.
- **Timing within loop B:** clip phase p is drawn on loop B's phase 17 + (p - 1) mod 16, so a clip
  built on loop B's body breathes with it.
- **Feet:** they stay planted on the idle's ground point (the pivot), as in loop B.
- **Facings:** all 8, in the carrier's order: 0 right-back, 1 right, 2 right-front, 3 front,
  4 left-front, 5 left, 6 left-back, 7 back (CARRIER_SKIRMISHER.md, "How a slot is chosen").
- **Frames:** primary frames only, with no `x` in-betweens.
- **Loop A** (984-1111, 1240-1367) stays the on-guard idle for the alert state and the celebrate.

Fallback: if the game ever restarted loop B during a clip (not seen in the code, unverified), the
clip would no longer end on phase 32. Its last phase would then wait for the next seam instead of
jumping.

## Slot layout

Each clip owns a whole 32-phase, 8-facing block above the Skirmisher's last slot, 2427:

| Clip | Kit | Block | Slot of phase p (1-32), facing f (0-7) |
|---|---|---|---|
| javelin spin | javelin (idle 984-1239) | 2428-2683 | 2428 + 8 x (p - 1) + f |
| glance at the sword | sword (idle 1240-1495) | 2684-2939 | 2684 + 8 x (p - 1) + f |
| practice swing | sword (idle 1240-1495) | 2940-3195 | 2940 + 8 x (p - 1) + f |

A 16-phase clip fills the first 128 slots of its block (the 16-phase spin: 2428-2555) and leaves the
rest out. A 32-phase clip fills its whole block.

## Rules for the atlas (for the build)

- **Where:** the clips go in the Vanguard's own atlas, `identity_units/Vanguard/body_skirmisher`. Each
  frame is an ordinary frames.tsv row (alt 0), counted in the manifest's "normal", with the same schema
  and page rules as today.
- **Completeness:** a clip may be absent. A clip that is present must be whole: phases 1-16 or 1-32
  in all 8 facings, and nothing after.
  - The offline checks fail any other clip, so install.ps1 refuses that build.
  - The plugin also turns such a clip off at load and keeps loop B.
- **Range:** nothing above slot 3195. No other unit may use slots above its carrier's.
- **Keep them out of `units/Vanguard`:** ByzantinePreview loads that older atlas, and its loader stops
  at slot 2427 (runtime/preview/src/PreviewCatalog.cs:61-62, FrameTable.cs:56-57).
- **Version gate:** ByzantineUnits 0.1.20 and older reject the whole Vanguard atlas when it holds any
  slot above 2427 ("slot N is outside 0-2427"), and the Vanguard then falls back to stock art. So
  clip frames must not reach the atlas that a 0.1.20 build or the dev.2 release uses until the lead
  says a 0.1.23 or later build ships with it. (0.1.21 and 0.1.22 would load the clips, but their
  schedule never starts one, because they read the end-of-pass frame as leaving the idle.) Until
  then, build them into a separate folder.

## What the offline checks prove

Run with `dotnet checks\bin\Release\net9.0\UnitsChecks.dll <game> <units> <art> source`:

- The layout above: three contiguous 256-slot blocks from 2428. The Vanguard's highest art slot is
  3195, and every other unit keeps its carrier's.
- The schedule, simulated as the game drives it (loop B's phases, then the end-of-pass frame, pass
  after pass) over 80 units and 300 passes, with the clip lengths as made (16, 32, 32):
  - clips start only on loop B's seam with their phase 1, and run one phase per native step on loop
    B's own phase;
  - loop B's phase 17 follows a clip's last phase, so nothing is held or doubled;
  - the end-of-pass frame never shows loop A: it keeps a playing clip's phase, or else shows loop B's
    first pose;
  - clips come 3-8 passes apart, in the right kit and in the facing the game asks for;
  - units that relax together start on different passes.
- Stopping and fallback: alert, celebrate, a kit change or another request stops a clip, while the
  one update a unit spends deciding in state 0 does not. A kit without clips keeps loop B.
- The alert idle (0.1.22): in state 8 every loop B request of either kit draws loop A, also through
  state 0, and nothing else moves. A relaxed unit that turns alert on the same image (an even-index
  unit) goes from loop B or a clip to loop A, and back, through the per-frame re-check.
- The atlas: each clip is reported as absent, whole (with its phase count) or off (a failure), and a
  slot above 3195 fails the atlas. These were tried on synthetic atlases in a scratch folder.

## What confirms it in game (after an install)

In `BepInEx\LogOutput.log`:

- **At startup**, for example: "Vanguard relaxed idle clips: javelin spin 16 phases; glance at the
  sword 32 phases; practice swing 32 phases. Each plays now and then in the relaxed idle (AI state
  11) of its kit."
- **The first relaxed pass:** "Vanguard: relaxed idle end-of-pass request for body_skirmisher slot
  984 (AI state 11) drawn from our slot 1112; later ones like it are not logged." The slot numbers
  vary with the unit's facing.
- **The first time each clip plays:** "Vanguard: first relaxed idle clip 'javelin spin' drawn over
  body_skirmisher slot 1112 from our slots 2428-2683; later ones are not logged."
