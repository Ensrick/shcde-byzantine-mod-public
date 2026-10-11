# R106 — forward thrust height and current armor comparison

**PROPOSED; author review pending.** No sprite export, runtime edits, source
replacement, installation or game launch. The author's “Better” records an
improvement to R105 shield fitting, followed by a new forward-height correction
and request for armor comparison; it is not blanket unit/action acceptance.

The exact R105D forward source is preserved. `scene_receipt.json` pins the
separate native candidate and original. The original 100-frame, 40fps action,
including torso drive and recovery, remains intact. A five-degree elevation
layer acts through the existing bounded right shoulder control, moving the
elbow, wrist, original fist and mounted lance together. It ramps in during
preparation, reaches its peak during forward delivery and fades out during
recovery. Original rest/end poses are retained. Peak lance-tip rise: **194 mm**.
The original elbow hinge, wrist/twist animation and weapon mount are unchanged.

Underlying human source is Quaternius UAL1 `Punch_Cross` (CC0), adapted through
the complete Border Rider R127 and Cataphract R66 action, then fitted to the
R93 current scale outfit. This is a local correction to the accepted whole
action, not a new raw-joint animation or mounted motion-capture claim. Original
source receipt and recovery remain the authority. R105 preserves the actual
shield grip and forearm frame; neither the shield nor the fist is refitted here.

`saved_checks.json` resolves the complete native integer/half-frame audit:

- 201 phases of each source/candidate, with actual nonempty surface selections.
- Original mesh coordinates, weights, UVs, material graphs and lance mount retained.
- Horse motion, left arm/shield, cloth/plume and other local joint bases unchanged.
- Original palm socket error no greater than 0.12 micrometers.
- No measured tested lance/body/shield or right forearm/chest triangle crossings.
- The imported boots-named mesh also includes the right arm bracer. Its 719
  right-arm points may follow the action; the remaining 2,989 lower-body/left-bracer
  points remain exactly unchanged at all 201 phases. This avoids classifying a
  correct arm movement as a damaged leg. Original helper failures are retained
  in `INCIDENT.md` and the private work folder.

These are finite checks, not continuous-time collision or clinical anatomical
certification. Original intentional glove/haft contacts are excluded explicitly.
Full native multi-angle visual self-review and the author's verdict remain
separate from numeric checks. Current shield stand-off and strap fitting are
inherited from R105; this round does not approve every shield or other action.

The completed manual review is recorded in `self_review.json`: all 100 quarter
frames, 26 side and 26 rear phases, eight matched delivery/grip/arm proofs, four
additional actual weapon-arm close-ups and eight armor views (172 native images).
The complete phase sheets and proofs were inspected; this is not a real-time
playback or independent reviewer claim. `raised_forward_thrust.mp4` retains the
100-frame, 40fps action; the decoded GIF retains its 2.5-second duration.

`armor_side_by_side.png` and `armor_full_body.png` show original steel lamellar
on the left and scale on the right, with matching rider pose, helmet, horse coat,
shield, camera, lighting and exposure. Each armor uses its matching horse armor.
Additional side/rear pairs are available. The same helmet is visibly darker
and smoother than either body armor; **its shader remains unchanged for this
comparison**. Native textures and metallic/leather distinctions are retained.
Object-level material slots are resolved explicitly; inspecting only the mesh
datablock's material list can report the wrong rendered armor.

## Reproduce locally

Requires the existing protected native inputs, Blender 4.4 and installed Python,
Pillow/numpy/FFmpeg. No downloads or dependency changes. One owned Blender job at
a time, two threads and two cores. Use new tags/output folders for repeated jobs;
the runner refuses to replace existing logs and render files.

1. `prepare.py` claims scope and freezes the original source/hash.
2. `run.ps1 -Script inventory.py -Tag inventory` inventories actual rig/materials.
3. `run.ps1 -Script build.py -Tag build` adds only the native shoulder layer.
4. `run.ps1 -Script render_comparison.py -Tag comparison` displays the original
   armor options transiently. No source is saved by the comparison helper.
5. `run.ps1 -Script check.py -Tag check` measures full original/candidate actions.
   `check_bracer_components.py` separately verifies unchanged lower-body/left-arm
   geometry and resolves the retained initial check's semantic-selection errors.
6. `run.ps1 -Script render_action.py -Tag render_action` produces the full native
   action plus matched delivery and arm/grip proofs. Cameras move around the
   unturned live actor; no rotation of its modifier hierarchy or physics rebake.
7. `compose_stills.py` / `finish.py` add only neutral presentation backing and
   labels. Motion MP4 retains 100 native frames at40fps, 2.5seconds; GIF uses the
   same action at20fps. Endpoint views remain in the phase sheets.
8. Inspect all phase sheets/proofs, then seal `self_review.json`, run `backup.py`
   and `record.py`. Private-index commit updates only owned art/evidence rows.

Original source files stay untouched. Exact private native/evidence backup is
verified entry-by-entry and linked by `backup_manifest.json`. Complete variant,
sprite routing, installation and in-game acceptance remain open.
