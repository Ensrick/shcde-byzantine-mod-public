# Animation playbook walk pilot — isolated candidate

This **noncombat process test** uses the approved shared CC0 tunic body as an
unchanged input. It does not edit `../../shared_humanoid.blend`, the Byzantine
spearman, its approved actions, or the separate static spear-grip trial. It is
not a finished game animation.

The builder performs these steps in order:

1. Import Quaternius **Universal Animation Library 1 Standard** (CC0 1.0
   Universal), `../../assets/UAL1_Standard.glb`, exact action `Walk_Loop`.
   The donor runs from frame **0 through 40**, with frame 40 matching frame 0.
2. Retarget all 65 bones onto a duplicate control rig using the playbook's
   `anim_cookbook.retarget_action` with rest-joint alignment. Preserve the full
   donor cycle while linearly retiming 0–40 onto 0–32 (33 keyed frames at
   30 fps; frame 32 is the seam duplicate).
3. Apply one upright-soldier posture layer: local-X −4° at `spine_02` and
   `spine_03`, +4° at `neck_01`. Use `layered_rotation(..., keep=1.0)` so **all**
   donor movement remains, including pelvis, legs, arms and chest. Add a
   10 mm world-Z walk baseline to match this body's review ground.
4. Sample each boot's lowest skinned vertex. For a penetrating sole, smooth
   the lift across adjacent frames and solve a small two-bone thigh/calf ankle
   target while retaining ankle XY, knee bend plane and foot facing. The
   largest applied lift is 17.3 mm; no frame needed the 22 mm safety limit.
5. Copy the control rig's evaluated full-body pose onto the unchanged deform
   rig and bake it with `anim_cookbook.bake_to_action`. All baked constraints
   are removed. Validate the saved candidate and render review outputs.

The [six-cycle preview](review/playbook_walk_six_cycles_30fps.mp4) plays
192 frames (6.4 seconds) at 30 fps, and the [eight-facing native-size sheet](review/eight_facings_three_phases_sprite_scale.png)
shows frames 0, 8, and 16 from every 45° direction at 96×120 pixels. These
are direct headless Blender renders of the candidate, not generated images.
The isolated scene is `Playbook_Walk_Pilot_CANDIDATE.blend` (7.1 MB compressed).
The build removes the imported donor rig, mesh, textures and unused source
actions before saving; it keeps the control rig and the raw, layered,
contact-corrected and baked pilot actions for inspection. The CC0 donor GLB
remains in `../../assets/` for a full rebuild.

## Measured result and limits

The baked bone-head positions match the control rig within **0.9 µm**. The
lowest keyed sole stays **1.0 mm above** the ground. The worst half-frame
sole penetrates **0.84 mm**, below the pilot's 1 mm tolerance. No frame-to-frame
local rotation exceeds 45°, and no quaternion sign flip was found. The loop's
first and final pose coincide within 0.1 µm at the sampled landmarks.

The **velocity seam fails the playbook's 20% target**. The UAL1 donor itself
has a discontinuity in foot velocity at the seam. Retiming it to 32 display
frames leaves a 44–56 mm/frame velocity jump at the two feet, about 102–128%
of the larger adjacent step. The pelvis/head jumps are 3.4–3.5 mm/frame,
about 32–38%. That could read as a hitch. We did **not** silently smooth the
last few poses because doing so can change a planted foot or pull a leg into
the ground. The six-cycle preview supports human review, but a contact-aware
seam pass is needed before this becomes a production walk.

We checked `Walk_Formal_Loop` as an alternate official UAL1 donor. It has
essentially the same foot velocity seam (about 1.01–1.22 times the adjacent
step), so it does not solve the problem and was not built into another
candidate.

This pilot does not implement or validate a spear, shield, grip socket,
hand-contact IK, weapon release, foot-skate compensation for an actor moving
through the game world, balance, collision with equipment, or combat timing.
Its ankle target pass corrects ground penetration; it is **not** a planted-foot
lock. Those checks remain separate gates in `../../../ANIMATION_PLAYBOOK.md`.
The sheet looks proportionate at sprite size on all facings; final motion
approval requires human playback review.

## Reproduce (Blender 4.4, headless)

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/shared_humanoid.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/build_pilot.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/Playbook_Walk_Pilot_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/validate_pilot.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/Playbook_Walk_Pilot_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/render_review.py
```

`build_pilot.py` writes the isolated blend and `metrics.json`;
`validate_pilot.py` writes `validation.json`; `render_review.py` writes the
movie, sheet and source stills. None of these commands launches the game or
uses the desktop.
