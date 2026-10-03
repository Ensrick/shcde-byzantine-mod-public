# Border Rider red Chi-Rho shield view — R50

**Rejected 2026-10-02:** this is the obsolete temporary procedural shield.
The author requires the current Sentinel shield and all seven approved patterns.
Replacement review: `../sentinel_shields_r51/`. Do not use R50 as current art.

Author request: show the existing shield with team color set to red.
The gold Chi-Rho, iron boss/rim and original board geometry are unchanged.

Source: R47 frame 1, `../straight_jab_r47/_work/Border_Rider_Straight_Low_Second_Jab_R47.blend`.
Recipe: `../../candidates/shared_mount/render_red_shield_r50.py`, run through
`art/varangian/gear/run_blender.ps1` with that source as `-Blend`.
Uses the atlas Cycles lights, 24 samples, and native `chi_rho_shield.RED` tint.

- `rider_red_shield.png`: original forearm attachment, shield face visible.
- `shield_red_front.png`: exact existing mesh, isolated upright display copy.
- `shield_red_quarter.png`: same display copy at a slight angle.
- `receipt.json`: source hash and static preservation checks.

The recipe copies the shield mesh and only its team-field material; it never
saves the source scene. All 50 original mesh-coordinate/topology/weight/UV hashes
and 65 original node-material signatures were unchanged. Original shield transform
and source file hash also passed. This is a static material/camera view, with no
new animation, runtime, sprite or deployment checks. Author review pending.

If changing the source, clear the cached context render or use a fresh output
folder before running; its current cache is the same R47/red tint from this task.
