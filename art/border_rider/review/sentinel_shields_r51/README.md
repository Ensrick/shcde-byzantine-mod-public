# Border Rider: approved Sentinel shield and seven patterns — R51

Author correction: the R50 procedural shield is the wrong temporary model.
Use the shield on the Sentinel and all of its approved patterns, with red team color.
R50 is rejected for this request; it is retained only as history.

The exact three-piece Sentinel assembly is appended from each saved scene in
`art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json`: rear handle, connected
painted board and textured metal rim. No central boss. Original donor vertices,
UVs, team attributes and packed surface/pattern images are retained. No artwork
is regenerated. The donor's source XY board/+Z face frame is fitted rigidly into
the rider's existing lowerarm attachment at 0.55 m diameter. Fingers and all poses
remain unchanged. Seven saved native review scenes are under ignored `_work/`.

Recipes: `../../candidates/shared_mount/sentinel_shields_r51.py` (Blender 4.4,
R47 source via `art/varangian/gear/run_blender.ps1`) and
`../../candidates/shared_mount/compose_sentinel_shields_r51.py` (Python/Pillow).
Cycles atlas lights, 24 samples. Face tint uses the Sentinel's existing red value
and native `SHCDE_Team_Color` node; fixed pattern art stays outside the team mask.

Images: `<pattern>_rider.png` and `<pattern>_shield.png`, plus the labeled seven-
pattern red sheet. `receipt.json` records the exact donors, candidates and static
preservation checks. Full bow/melee contact sweeps, rear grip fitting, sprite
export and the per-player shuffled runtime pattern pool remain later work.
These shield fittings are awaiting author review. No game deployment.

Fresh-reopen checks passed for all seven saved candidates: 50 original meshes,
65 original node materials, two frame-1 rig poses, ten original action key sets
and 52 original mesh/rig attachments were preserved per candidate. Each new root
is attached to the native `lowerarm_l`, with three donor parts and the packed
fixed-pattern artwork plus an explicit 178-face team region. Actual appended
object/material/mask names are in `saved_checks.json` for later export integration.
These checks do not certify full-motion hand contact or collision clearance.
All 14 raw views and both labeled sheets were visually inspected.

Donor object names can have saved numeric suffixes. Resolve each semantic source
stem uniquely within that library, rather than assuming all seven scenes have
identical names. Original donor hashes remain mandatory. Cached render files are
valid only for this exact source/donor/red-tint review; use a new output folder
or clear that local cache when changing an input.
