# Hoplite B4 melee reach candidate

This is an **offline review candidate**, not an installed animation. It preserves
the approved B3 action and uniform-scale base. The only authored change is the
underarm thrust at phase 4: the hand reaches 50 mm farther along the spear and
the body travels 5 mm farther forward. Across the three pitches, the grip ends
54–55 mm farther along the spear's axis. The drive at phase 3 and all other
phases remain the B3 poses (floating-point solve differences below 0.000003 in
the stored quaternions). The shield and all three spear pitch variants remain.

This addresses **thrust length and spacing only**. At game scale, the phase 2→3
and 3→4 body steps are now about 20.5/19.6 px; B3 had 20.5/17.9 px. The spear
tip steps are also more even: level 21.3/20.1 px versus B3 21.3/17.6 px.
It does **not** make the attack slower. The native Pikeman has eight sprite poses
per pitch/facing and a fixed three updates per table entry at 40 updates/s.
Its two short thrust variants still last 0.53 s; the long thrust and overhead
variants still last 1.13 s. No sprite edit can change those durations. The
8→3 overhand-to-underarm jump also remains about 34–38 px of body movement.

## Review

- [Before/after, facing 1](../review/b4_melee_reach_before_after.png)
- [Level, all facings](../review/b4_melee_reach_level_all_facings.png)
- [Up, all facings](../review/b4_melee_reach_up_all_facings.png)
- [Down, all facings](../review/b4_melee_reach_down_all_facings.png)
- [Native-timing 40 fps movie](../review/b4_melee_reach_game_timing_40fps.mp4)

The numerical check covers 24 poses × 8 facings, 40 fps review playback,
unchanged non-thrust poses, the straight-wrist grip (<8°), zero new body/prop
overlaps outside the deliberate spear-in-hand contact, and head/helmet-to-shield
clearance no worse than B3. Run it with
`py -3 art/hoplite/actions/b4_melee/verify_candidate.py`.

Rebuild from the approved base with headless Blender 4.4:

```powershell
$exe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
& $exe --background -t 2 --factory-startup --python-exit-code 1 `
    art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
    --python art/hoplite/actions/b4_melee_reach.py
py -3 art/hoplite/actions/b4_melee/compose_sheet.py
py -3 art/hoplite/actions/b4_melee/verify_candidate.py
```

The builder redirects all JSON and rendered PNG output to `b4_melee/` and
`_work/b4_melee/`; it does not modify B3. It writes only review media under
`review/` and never installs into the game. As with all art here, run Blender
at below-normal process priority when the author is using the PC.

## Actual smoother/slower playback route

An exact-tagged private animation route is necessary. The Pikeman's state 106
selects one of three pitch blocks (up 290–353, level 354–417, down 418–481),
eight facings and eight phases. Its four attack variant tables are
`2,3,4,4,3,2,1`; `1,2,3,4,4,4,4,3,3,2,2,1,1,1,1`; the short table again;
and `5,6,6,7,7,8,8,8,8,8,8,3,2,1,1`. The phase-4 hit sound occurs on
counter 3 for the first three variants; the fourth triggers sound at phase 7
before its phase-8 strike. State 107 (attacking buildings) reuses level frames
with a *four*-update entry, so it needs its own mapping. The measured evidence
is in `art/hoplite/CARRIER_PIKEMAN.md`.

At the native attack rate, a renderer-only private atlas can add two blended
body/prop frames between each distinct pose per table entry and select them by
the native counter's sub-update, variant, pitch and facing. It must include the
8→3 regrip transition, rather than blindly treating the eight phases as a
linear loop. It must apply only to exact-tagged Hoplites, and revert to the
carrier sprite on identity loss, save reload, renderer reuse and preview
failure. This would smooth **the pictures**, not the duration.

For a genuinely slower attack, merely increasing the native delay is unsafe:
the decompiled code applies melee damage per valid-target update, independently
of the sprite hit beat, so slowing state playback would change damage. A
tagged-only timing change needs a matching damage-cadence and sound review,
then in-game author QA. Until that exists, do not label this candidate a
complete answer to the slower/smoother request or promote it over B3.
