# Sword Inspection Idle R12

Author approved the shown R11 static equipment/rest on2026-10-09: "Very good,
I like it. Looks good from all angles". This does not approve full motion or
finish the extra arm-tuck experiment. Use R11's exact saved appearance.

New direction: always show matching cloak/mantle ON and OFF. Create a slow
complete idle: lift the sword point up and outward, look toward it, and lower
the sword hand back beside the hip. Preserve original fists, blade size,
shield fittings, rig rest and native limits. Separate action, no installation.

Private source: candidate_n/equipment_size_r11.blend SHA256
6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1.
The human-authored CC0 Quaternius UAL2 Idle_Shield_Loop was rendered and its
multiview overview inspected. It provides a modest spine-breath contribution
only: no embedded sword/shield, and no blade-inspection gesture. Its original
GLB remains unchanged. The new lift and gaze are authored, not a donor transfer.
No local AI animation is cited as an anatomical quality benchmark.

## Action And Protected Details

Frame61..301 at30fps is eight seconds: rest0..0.6s, raise0.6..2.8s,
inspect2.8..4.7s, lower4.7..7.4s, rest7.4..8s. Head/neck look follows a real
point55 percent along the blade with bounded relative yaw/pitch. Right upper
arm and elbow move together; inherited wrist and all fingers stay unchanged.
Feet, hip and shield chain retain their approved local pose. The source native
anatomy profile remains active before keys; gaze/spine are the only additional
protected-pose exclusions, not relaxed joint ranges.

Sword/shield kit uses exact hand-relative native CHILD_OF dependencies, including
fractional phases. No independent weapon wobble or reversed grasp. New native
cloth copies start from the approved drape, use the actual upper source seam
as the hard-attachment band, and graded native rest support. Noise-free headwind
and damping are scoped to this trial. Original garments remain hidden/intact.
Raw301-frame native cloth samples are retained, then frozen as absolute linear
shape keys: no live physics, postfilter or corrective projection during rendering.

## Reproduction

Run headless Blender5.2 with `--python-exit-code1`, then the bundled Python.
Private root: `%LOCALAPPDATA%/Temp/hospitaller-sword-inspection-r12-20261009`.
Each output folder must be new; failed trials are retained, never overwritten.

1. `inspect_source.py` inventories the approved equipment/rig.
2. `build_idle.py --out ROOT/body_c` seals source identities and creates the full action.
3. `fit_gaze.py --source ROOT/body_c/inspection_precloth.blend --out ROOT/body_d`
   adds blade-aware gaze and exact native gear dependencies.
4. `bake_cloth.py --source ROOT/body_d/inspection_precloth.blend --out ROOT/cloth_c --guided --wind-strength 5`
   creates raw native and frozen garment playback. See FAILURE_REVIEW for A/B.
5. `audit_idle.py --source ROOT/cloth_c/inspection_frozen.blend --out ROOT/audit_c.json`
   reopens the untrimmed artifact and tests real joints, preserved source, mounts,
   nonempty equipped surfaces and frozen/raw sample equality.
6. `render_idle.py --source ROOT/cloth_c/inspection_frozen.blend --out ROOT/views_c --gpu --trim --persistent --samples 32 --size 360`
   renders the full15fps six-camera action with native neutral/mask passes.
7. `compose_idle.py --raw ROOT/views_c --out ROOT/media_c --publish C:/Users/danjo/Downloads`
   creates matching ON/OFF GIFs, decoded chronology and phase comparison.
8. `check_return.py --source ROOT/cloth_c/inspection_frozen.blend --out ROOT/return_c.json`
   records the actual saved gaze and cloth loop. Then
   `record.py --candidate ROOT/cloth_c/inspection_frozen.blend --audit ROOT/audit_c.json --return-check ROOT/return_c.json --raw ROOT/views_c --media ROOT/media_c --out manifest.json`
   binds actual bytes/receipts. `test_record.py --root ROOT` exercises real receipts
   plus corruptions. Neither test manufactures author acceptance.

Blender script arguments follow its `--` separator. `check_return.py` measures
saved world-space garment drift and actual fractional held gaze; native cloth
receipt deltas are local coordinates, not automatically world-space distances.
The durable manifest and visual_review record actual results, not this recipe.

## Review Limits

State: PROPOSED. R11 shown appearance is approved; R12 motion is not yet approved.
Native joint/triangle screening is scoped, not clinical anatomy, continuous
containment or complete strap deformation. Cloth contacts and loop drift are
recorded separately, not converted into a clean-contact pass. Heater1 is used
for this motion; other shield motion/cloth coverage remains open. Full action
bank, source-rights clearance, sprite export, installation and game remain open.
Nothing in runtime, config, sprites or the live installation is changed.
