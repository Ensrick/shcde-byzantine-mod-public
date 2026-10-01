# Hoplite B6 relaxed rest, and the Hoplite's per-action approval list

The cadence since 2026-09-30 (ART_PROCESS.md section 2): each animation is approved on its 3D review package
(several angles, the atlas-path renders with the team tint and the helmet flag), no sprites per change; the whole
unit gets one FINAL and one render once every animation has an approved first look. This list is that record.

## Per-action approval list

The current authority is [the Hoplite approval ledger](../../APPROVALS.md).
This detailed rest/build record preserves earlier approvals; a refreshed
costume review does not reset accepted motion.

| Action (carrier slots) | Approved build | Commit | Date | Package | Deferred items |
|---|---|---|---|---|---|
| Rest (sit and rest, 222-253) | `b6_rest_relaxed/D3/rest.json`, `Hoplite_B6_Rest_Relaxed_D3_Phases` | 229513c | 2026-09-30, the author: "That's excellent, I like it" | `art/hoplite/review/rest_round5_2026-09-30/` | the elbow folds to 129 deg and swings 10 cm in the move (phases 6-8); the board stands 26 mm ahead of the toe and rests on the skirt at the knee, not the shin (a grounded board under 22 deg of lean cannot reach it); the wrist bends 19 deg down to lay the palm on the rim (the rim is 18 cm below the shoulder); the sprite renderer (`render_hoplite_rest.py`) does not yet key the left fingers per phase (`left_digit_pose_wxyz_per_phase`), `review/tools/atlas_clip.py` does |
| Walk (0-127, x) | **APPROVED**: unchanged `b3/walk.json`; earlier direction retained it as the slower gait | 042b40a (review package) | 2026-09-30, the author: "Walk is excellent"; recalls it already being fine | `art/hoplite/review/walk_round2_2026-09-30/`, approved current look with all halfway poses | |
| Idle / alert (192-221; private all-facing alert track) | unchanged `b4/alert.json`, with `b3/alert.json` native fallback tables separately labeled | 86eaf7d (review package) | 2026-09-30, the author: "Good, I think we've got all his animations complete then" | `art/hoplite/review/alert_round1_2026-09-30/` | this accepts the delivered idle/alert; remaining unseen actions are not retroactively marked approved |
| Melee up / level / down (290-481) | **APPROVED in game**, installed `b3/melee*.json` with `b4_melee/` reach at phase 4 | | Reaffirmed 2026-09-30: "Last I checked, it was great in game for all melee, high low, level all" | Existing in-game attacks | Separate smoother/slower B5 candidate unfinished and unapproved |
| Dig and fill (482-601) | **Both motions approved in game**, installed `b4_dig/dig.json` and reverse fill | | Reaffirmed 2026-09-30: "Last I checked moat filling/digging was good" | Existing in-game moat actions | Shovel and dirt a bit too bright; material/render polish open (author, 2026-09-30) |
| Deaths back / back arrow / forward (602-1177) | not yet reviewed (installed: `b3/death_*.json`, `b4_arrow/` smaller arrow) | | | | |
| Celebrate (128-191) | not yet reviewed (installed: `b3/celebrate.json`; the cheer trigger is source-only, H-08) | | | | |
| Jog / run (private track, no Pikeman slots) | B3 jog **REJECTED** as too jumpy; free Quaternius `Sprint_Loop` round 1 gait **conditionally accepted**; round 2 slower/lower carry **under review** | | "That will do if we slow it down", then lower right arm/spear requested, 2026-09-30 | `art/hoplite/review/run_round2_2026-09-30/` | Not installed; travel timing and gait switching remain open (H-05) |
| Ladder climb (private track) | not yet reviewed (staged: `b4_ladder_climb/`; off by default, H-06) | | | | |

## The rest's history in this folder

Completion audit, 2026-09-30: every baseline action in the table exists, but
the requested smoother melee remains a data/table candidate in
`b5_melee_smooth/`, and the Hoplite-specific ladder-destruction fall is not
authored (`sprites/candidates/ladder/FALL_FEASIBILITY.md`). Jog and ladder
gameplay integration remain separate open runtime work. The full unit is
not yet FINAL for one sprite build.

- `build.py`: round 3 (options A / B: the shield beside the left boot, the fist on the rim, one lifted step); rejected.
- `build_d2.py`: round 4 (D2: the shield in front of the leg, the open hand over the rim, the step); rejected
  (the step unbalances him; the board's angle; the hand hovered over the rim).
- `build_d3.py`: round 5 (D3: C's stance, the board nearly upright in front of the leg, the palm on the rim);
  APPROVED. Imports build_d2's board, hand and lane pieces.

Every builder writes `<option>/rest.json` (the shield's per-phase matrices and the left hand's per-phase finger
pose in meta) and `<option>/checks.json` (the gates: bone lengths, knees, strain per region, crossings, feet,
balance, the move's numbers). Blender 4.4 headless, on the uniform-scale base:

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
        --python art/hoplite/actions/b6_rest_relaxed/build_d3.py
