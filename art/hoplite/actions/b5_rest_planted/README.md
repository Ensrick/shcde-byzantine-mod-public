# Hoplite relaxed-idle stance and shield candidate C

The installed eight-facing B4 rest looked as though the Hoplite stepped
forward and set his shield far in front. Offline rig inspection showed that
the feet, knees and pelvis did **not** travel during B4's 32 phases. The
shield's lower vertex did travel from `(0.200,-0.355,0.508)` to
`(0.347,-0.396,-0.003)` metres in world space, and the inherited alert stance
put the ankles 0.521 m apart. Together they made the silhouette read as a
wide forward step.

Candidate A (`rest.json`) changes the shield's ground target from `(0.34,
-0.28)` to `(0.23,-0.33)` in B3 forward/right coordinates. The B4 contact
pivot is increased from 5° to 8° so the hand remains clear. Feet and upper
body otherwise match the installed source. Candidate C (`lateral/rest.json`)
then retains **exactly** the alert entry pose at phase 1 and settles each
foot laterally inward by 0.06 m through phases 2–8 with smoothstep easing.
There is no fore-aft travel or lift. The maximum lateral travel in one native
phase is 12.77 mm, under 0.75 game pixel at 57 px/m. This is a subtle
settling motion, rather than a step; the author should still QA it in game.

The serialized C action differs from A only in six leg bones after phase 1:
both thighs, calves and feet. The shield, arms, spear, torso, model, lighting,
team mask and timing are preserved. The exact C action has 0 hand/shield
intersections (14.9 mm minimum clearance after phase 8), 0 shield/body
intersections after phase 1, ground-contact soles at all phases, and an
unchanged first frame. `lateral/geometry_validation.json` records those
checks against the action file SHA-256. The baseline phase-1 shield/body
contact is inherited from the approved alert pose.

Offline review: `review_A_B_native.png` and `review_A_C_native.png` show
native-size facings 0, 2, 3 and 6 at five phases (enlarged 3× for display).
`review_A_C_40fps_timing.gif` shows every consecutive front-facing phase,
each held for the carrier's three 40 Hz updates.

**QA note:** `review_C_transition_p04_p11.png` shows a quick left-elbow
reposition between phases 7 and 8 while the hand transfers to the shield's
rim. The source B3 IK elbow changes by 124 mm there; this B5 shield location
changes it by 146 mm. It is visible in the consecutive frames and remains a
separate animation-polish issue. The current candidate corrects the stance
and shield location only; do not describe the whole transition as fully
smoothed until the author checks it in game.

Build the source action headlessly from the approved base Blender file:

```powershell
$blend = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
& $blender --background -t 2 --factory-startup --python-exit-code 1 $blend --python art/hoplite/actions/b5_rest_planted/build.py -- quick
& $blender --background -t 2 --factory-startup --python-exit-code 1 $blend --python art/hoplite/actions/b5_rest_planted/build_lateral.py
& $blender --background -t 2 --factory-startup --python-exit-code 1 $blend --python art/hoplite/actions/b5_rest_planted/check_lateral_geometry.py
```

Render all 256 phases/facings into a new isolated root, then run the same
approved 64-sample finish, Archer shield colour correction, 0.90 darker team
paint, and 0.9 sprite-scale/1.0 team-mask pack as B4. The renderer's B4
defaults remain intact; use its explicit B5 flags:

```powershell
& $blender --background -t 2 --factory-startup --python-exit-code 1 --python runtime/preview/tools/render_hoplite_rest.py -- `
  --out runtime/preview/out/hoplite_rest_b5_lateral_raw `
  --base-config art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json `
  --all-facings --action-source b5_rest_planted/lateral/rest.json `
  --action-name Hoplite_B5_Rest_Lateral_Phases --resume
```

Do not stage or install a partial atlas. The paired game runtime already
supports the 256-frame directional route; this change is art-only.

After `raw/rest_private/frames.json` exists and all 256 team masks are
present, run `art/hoplite/actions/b5_rest_planted/finish_lateral.ps1` from the
repository root. It produces an isolated final atlas at
`runtime/preview/out/hoplite_rest_b5_lateral_candidate/units/Hoplite/body_pikeman_rest`,
checks the darker team colour and complete 256-slot pack, and demands that
all eight phase-1 colours **and** masks match the prior B4 atlas pixel for
pixel. The script refuses to overwrite an existing candidate. Installation
is a separate, selective art-only action after review; it never runs the game.
