# R58 — short chest-clasped shoulder mantle

2026-10-03. Author: **“Have it clasp to his chest and hang over his shoulders like
a mantle.”** Current result is a **stationary 3D fitting candidate**, awaiting
author review. It is not installed, not a finished idle animation, and not a
replacement for the accepted melee/death scenes.

## Review files

- `mantle_four_views.jpg`: front, side, back, game camera.
- `mantle_before_after.jpg`: matched front/back comparisons.
- `_work/Border_Rider_Chest_Clasp_Mantle_R58_CLASP_FIT_DRAFT.blend`: current native
  fitting scene. The source rig remains present; reviewed display meshes contain
  frozen evaluated samples. Do not use this rest-only review as the production
  animated unit.
- `receipt.json`, `saved_checks.json`, `render_receipt.json`: exact input/output
  hashes, actual solver coverage and native render provenance.
- `rebuild_input_checks.json`: independent source reconstruction check.

The mantle has a continuous shoulder/back panel, a front opening whose fabric
tips meet the chest clasp, and shorter side panels. The rejected cord closure is
hidden. Fabric uses a rough procedural material marked `team_colour`, with the
`BR_R58_Team_Tint` RGB node; red is the review color. Live tint/mask integration
with the sprite exporter remains to be checked.

The slung spear's **review carry position moves 0.065 m rearward** to accommodate
the new cloth. Its geometry, scale, UVs and original source scenes are unchanged.
No hand-held melee/palm mount changed. Regenerate the sling from the new carry
anchor when integrating motion; do not silently apply this world-space review
offset to a weapon held in the hand.

## What was actually checked

- 61 native Blender 4.4 gravity-cloth samples; wind/turbulence/pressure off.
  Frozen display key coordinates match the stored native samples exactly.
- Fresh-open comparison: **28 protected review meshes**, all stored source pose
  keys, UVs, material mappings and shader signatures match the original R58
  preparation. Original uniform-scale source file hash is unchanged.
- Actual collision physics was enabled during baking on an explicit collection:
  segmented closed armor proxies plus arms, horse and shield. Proxy roles are
  torso, left shoulder, right shoulder and hood/head; selections are nonempty and
  recorded. Detailed layered armor collider is disabled, and proxy geometry is
  hidden only for the frozen render. The visible original armor is unchanged.
- Self collision and spear/quiver solver colliders are **off in this fitting
  pass**. Their actual surfaces remain in the contact screening. The final rigid
  spear carry fit clears the smoothed/thickened cape at 13 sampled fitting frames.
- Cage contact screening, before that spear carry fit, still reports armor
  intersections: 63 triangle pairs at the final frame. Arm, horse, quiver and
  shield-board counts are zero there; the shield had up to 5 pairs while settling.
  These are diagnostics, not penetration depths or continuous-contact proof.
  Final smoothed armor clearance and all animated poses still need work.
- Source reconstruction gives identical starting coordinates (maximum error
  **0 m**) and matching cloak/body/proxy topology, weights, UVs and cloak shader.
  The newly generated untextured clasp sphere has equivalent oriented faces;
  unused sphere UV-loop ordering is excluded. The combined fresh-run simulation
  was not repeated; the saved native bake was audited separately.

## Rebuild without repeating the rejected tests

Run from the repository root, with the existing R14/R51 source assets present.
For a separate output directory, set the task-specific `BR_MANTLE_REVIEW_DIR`
environment variable. Use one owned Blender job at a time.

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/mantle_r58.py -Tag br_mantle_rebuild -ScriptArgs rebuild-final
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/mantle_r58/_work/Border_Rider_Chest_Clasp_Mantle_R58_CLASP_FIT_DRAFT.blend -Script art/border_rider/candidates/shared_mount/mantle_r58.py -Tag br_mantle_audit -ScriptArgs audit
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/mantle_r58/_work/Border_Rider_Chest_Clasp_Mantle_R58_CLASP_FIT_DRAFT.blend -Script art/border_rider/candidates/shared_mount/mantle_r58.py -Tag br_mantle_render -ScriptArgs render
```

Then run `candidates/shared_mount/compose_mantle_r58.py` with the bundled Python
and Pillow. It checks render hashes before making the comparison sheets. It
layouts native renders; it does not generate or repaint model pixels.

`rebuild-input` performs the tested source preparation without simulation.
`rebuild-final` uses those same preparation stages and runs only the final cloth
bake. Historical diagnostic modes/receipts remain for failure analysis; do not
repeat `fit`, full layered bakes or the broad-hull bake as a default workflow.

## Local process findings and next steps

The early garment intersected the armor before simulation. A broad closed hull
then filled the neck/shoulder cavity and widened the sewn neckline to shoulder
width, making a curtain. Checking only that 49 pins existed did not catch that.
Inspect their actual world positions and neckline width. Use anatomical proxy
regions and inspect front/side/back views before rendering full motion.

Several solver changes were combined (explicit collision collection, visible
proxies during baking, segmented envelope, material settings and equipment/self
collision isolation). This is a local fitting result, not proof of a single
cause or a generally reliable cloth/animation pipeline. Blender's documented
[cloth collisions](https://docs.blender.org/manual/en/4.4/physics/cloth/settings/collisions.html)
and [pinning](https://docs.blender.org/manual/en/4.4/physics/cloth/settings/shape.html)
describe the underlying tools, not this unit's quality.

Next: review the mantle shape; resolve remaining armor contacts; bind neckline
and clasp to the actual animated chest; recache relaxed/selected/riding/shooting/
melee/victory/deaths with enabled body/equipment collisions and no wind/noise.
Verify team masks and all horse/aim directions before sprite export. The separate
**R57 bow/shield fit failed and remains open**; preserve the accepted melee setup
while correcting it. No runtime, unit stats or installed files changed here.
