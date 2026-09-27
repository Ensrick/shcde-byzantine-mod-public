# Hoplite walk, jog, and movement speed: source-only route

Status: research and integration plan, 2026-09-26. Nothing in this document is installed or
enabled. The approved B3 walk and every stock Pikeman remain unchanged.

## Read-only movement evidence now staged (2026-09-27)

`HopliteMovementTrace` is an opt-in source-only diagnostic. It does **not** enable the jog,
change unit speed, or affect stock troops. It starts after a live, exact-tagged Hoplite appears,
then records up to three minutes of native ticks for at most four Hoplites and two each of stock
Pikemen, Archers, and Crossbowmen. It writes AI/path state, selection, speed/bonus/delay,
attempt marker, unit clock, world position, and direction to
`BepInEx/config/ByzantinePreview/HopliteMovementTrace-*.tsv`. Multiplayer is excluded.
Enable `[Hoplite] MovementTrace = true` in `BepInEx/config/ByzantinePreview.cfg` before an
author-initiated game start. The plugin remains silent until a tagged Hoplite exists. For a
useful trace, place one of each comparison unit on flat open ground, give the Hoplite a solo
move order, then give it a mixed group order with a Crossbowman. Note the tick boundaries from
the TSV and summarize each interval separately with
`py -3 runtime/preview/tools/summarize_hoplite_movement.py TRACE.tsv --ticks START:END`.
Repeat on a sloped/blocked route. The summary reports marker intervals, actual substeps per
update, and negative-bonus pauses; it does not infer whether units belong to a group.
The source builds and offline checks pass, but this trace has not been installed or captured.

The current main Hoplite atlas has scale 0.90 and team-mask strength 1.0. The matching staged
jog is `out/hoplite_archer_colour_jog/units/Hoplite/body_pikeman_jog/` with 128 primary and
128 alternate frames at those same settings. The older `hoplite_team_colour_jog` candidate
uses strength 0.76; do not pair it with the current main atlas.

## What is measured

The installed `CrusaderDE.dll` with SHA-256
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2` has speed-table
entries Archer (type 22) = **1**, Crossbowman (23) = **2**, Pikeman (25) = **2** at RVA `0x3230C0`.
I reread those three DWORDs directly from the binary. The Pikeman's ordinary movement uses only
sprite slots 0–127 (+ 0x–127x half-step images), 16 phases × 8 facings; there is no native Pikeman
run range or native jog choice (`CARRIER_PIKEMAN.md`). A stock Pikeman's walk phase advances on
each movement attempt. On flat ground with no speed bonus/path delay, its interval is `2 + 1 = 3`
native updates. The Archer's *walking* tier is `1 + 1 = 2` updates. The Crossbowman's state 101
assigns sprite base 1 and speed bonus zero in the same DLL (`FUN_180141DA0`, lines
184707–184720), so it normally walks at the tier-2 interval. An Archer can also *run* (two
sub-steps per three updates), which is faster than its tier-1 walking rate. Do not describe the
figures below as an absolute race against a running Archer.

| Flat-ground, one-sub-step movement | Updates per step | Relative to Crossbowman |
| --- | ---: | ---: |
| Crossbowman / stock Pikeman | 3 | 1.00× |
| Proposed Hoplite jog | **2.5 average** (alternating 3, 2) | **1.20×** |
| Archer walking tier | 2 | 1.50× |

The proposed pace is 0.80× the Archer's *walking* tier. At the default 40 updates/s, a
16-phase jog loop takes nominally 40 updates, or 1.0 s; B3 walking takes 48 updates, or 1.2 s.
The B3 authored jog has 16 primary + 16 in-between poses for each of eight facings (256 sprite
images). It comes from UAL1 `Jog_Fwd_Loop` and was visually authored as a light jog, with a
1.70 m pose-cycle stride. These are animation measurements, not a guarantee of ground-foot
locking in game.

## Isolated implementation route

1. Render the approved `actions/b3/jog.json` into a **private** Hoplite atlas at the same camera,
   pivot, light, team mask, and frame convention as the B3 walk. It is not listed in
   `art/hoplite/sprites/sprite_config.json`. The art candidate is now staged at
   `runtime/preview/out/hoplite_team_colour_jog/units/Hoplite/body_pikeman_jog/`,
   separate from the native Pikeman carrier. `tools/render_hoplite_jog.py` supplied
   isolated primary and `x` blocks; all **256 frames** rendered, finished, and packed
   without clipping (minimum finished-canvas margin 65 px). The strict checker verified
   the 0.76 team mask, 0.90 world scale, approved model and materials, pivots, and all
   packed crop/page hashes. The native-size all-facing and palette sheets are listed in
   `HOPLITE_JOG_ART.md`. This is an uninstalled art candidate, not in-game approval.
2. Load that atlas as an optional file beside `body_pikeman`, never as a normal GM/carrier file.
   Fail closed if any of the 256 images or their pivots/masks are missing. Keep the existing B3
   walk as the default. The exact saved Hoplite global ID must gate every private frame; an
   ordinary Pikeman must never be able to receive it when renderer IDs are recycled.
3. In the renderer, map a native walking slot `8*phase + facing` (0–127) to the private jog
   primary and map the corresponding native `x` to the jog `x`. Read the live facing on every
   request. Initially, apply the jog only to **ordinary state 101 travel** when the separately
   measured intent gate says the Hoplite is free to jog. Keep special movement states 105/122
   and the approaches to dig/fill (124/125) on the B3 walk until their gameplay meanings and
   pace are observed. Never apply it at rest, in combat, or on death. The gait should change on
   a cycle/footfall boundary to avoid a pose snap. Repaint the latest native frame whenever the
   tagged identity, travel state, renderer binding, or private art becomes invalid.
4. Separately, use a per-instance movement helper for exact-tagged Hoplites. The native step gate
   uses active speed `r_CurrentSpeed2`, signed `r_SpeedBonus`, path delay
   `r_PathPlanRelated1`, and one update. After a completed movement attempt (change in
   `r_AliveTicks1`), native `0x19B260` recalculates active speed; on **alternate attempts only**,
   temporarily reduce that Hoplite's active speed by one, never below zero. On flat ground this
   schedules intervals 3,2,3,2... = 2.5 updates on average. Preserve the native terrain delta;
   do not edit the global Pikeman speed table, world position, animation counter, or any other
   unit. The sibling Ranger/Hobilar speed helpers demonstrate marker-gated per-unit timing and
   restoring a pending edit when a unit stops (`../ranger-sprite-prototype/runtime/HobilarSpeedRuntime.cs`).
5. For the requested **walk in slower formations**, do not infer jog solely from “state 101.”
   Pikeman state 101 has a special `+0x28A >= 71` path that sets speed bonus -1 and can freeze
   its last walk image. The meaning of that field and the effects of formation speed control are
   still unverified. The runtime must first trace native path, speed bonus, active speed, actual
   marker intervals, and group order state under both solo and mixed-speed movement. Then gate
   the speed helper and jog art off the measured **travel intent**. Until this distinction is
   proven, keep B3 walk and tier-2 speed in all in-game paths; an always-on jog would misrepresent
   slower group travel.

The 3/2 alternation is only a **nominal flat-ground midpoint**. Path penalties add to each
interval, so a terrain interval of 5 becomes 5,4 rather than a fixed 2.5. That preserves the
game's terrain delay but changes percentage speed. The scheduler must suppress reductions if
the native active speed is already zero, a no-step pause uses bonus -1, or the unit leaves a
valid travel path. Clear per-global-ID scheduling state on death, identity loss, save/load, unit
reuse, and preview failure. No multiplayer mutation until its synchronization behavior has
been explicitly validated.

## Required acceptance trace, when the author starts the game

Record a **tagged Hoplite**, an ordinary Pikeman, Crossbowman, and Archer in one flat-ground
straight route, plus a mixed-speed selected group and a sloped/blocked route. For every native
update, log global ID, type, AI state, path state, current/base speed, speed bonus, path delay,
`r_AliveTicks1`, walk phase, rendered slot/`x`, direction, and world X/Y. Compare completed
sub-steps per native update and marker intervals, not just wall-clock video length. The Hoplite
should show a 3,2 interval alternation only in ordinary solo travel, a smooth 16-phase jog
through all eight facings, and B3 walking when the native/group route slows it. Ordinary units
must keep their own speed and sprites, including after save/reload and ID recycling. Visually
review foot planting and the spear/shield at game size; the authored 1.70 m cycle may need
resampling once the actual world displacement is known.

All timing/appearance claims beyond the static tables above require this live trace. Do not
install or call the jog complete on the strength of the offline render alone.
