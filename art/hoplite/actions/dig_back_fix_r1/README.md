# Dig/back shield correction R1 — 2026-10-03

Author reports a backward left knee in-game and an unstable back shield; requests
dig/fill review and easy motion reuse across human characters. Installed B4 dig
and B3 cheer sources were resolved independently of current appearance.

R1 retains B4's whole action, arms/torso/right leg, both grips, tool/clod paths,
finger data and phase timing. Only the left leg's bend plane is corrected, with
the original ankle matrix preserved, and the shield's source track is replaced
by one fixed back socket. No model geometry, native runtime or game file changed.

The original left knee is behind the hip/ankle line in every source phase:
86–174mm backward. R1 is112–219mm forward with a rest-calibrated thigh/calf roll;
ankle error below0.001mm. The fixed shield mount uses-45degrees, zero added
stand-off, and zero sampled shield/body/helmet/shovel triangle crossings across
the complete loop. These are scoped measurements, not anatomical certification.

Fresh saved-scene checks cover375 body and135 prop matrices, all15 phases, all
21 source meshes/UV/weights,65 global rest bones and9 original actions. Source
scene and B4 JSON hashes stay unchanged. Shield attachment matrix error is below
0.000001. Sole heights remain near the existing-3mm contact level, above the
configured-4mm ground. Full phase sheets from game/side/rear were inspected;
GIF decoded pixels/durations and unclipped crops verified. Playback remains a
held phase bank at15×100ms; reverse fill is provided.

Rendering uses current atlas Cycles/material settings, red team tint, the
existing brightness polish for tool/soil and proper fixed-color star exclusion.
No appearance change is proposed. The star-shield scene is a current approved
appearance example, not a new shield variant.

Reproduce headlessly from repository root, Blender4.4/2CPU threads:

1. Open `art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend` with
   `--python art/hoplite/actions/dig_back_fix_r1/probe.py`, then `build.py`.
2. Open `art/hoplite/shield_icon_candidate/star_pattern_round2/scalloped_star/hoplite_scalloped_star.blend`
   with `--python art/hoplite/actions/dig_back_fix_r1/render.py`.
3. Run bundled Python with `art/hoplite/actions/dig_back_fix_r1/compose.py`.
4. Open saved `out/hoplite_dig_back_fix_r1.blend` with `--python .../verify.py`.

Shared handoff: `art/shared_motions/HUMAN_MOTION_HANDOFF.md`. Both corrected dig
and unchanged cheer were transferred to isolated Vanguard scenes with exact
sampled body FK; target equipment is not approved by that test.

**Pending author review; no sprite export, installation or game launch.**
Existing approved combat, movement/size, climbing, deaths and audio are retained.
