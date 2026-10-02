# R37 — independent horse heading and rider aim

**Rejected by author, 2026-10-01:** the upper body drifts off the lower body,
especially the lower row of aiming views. Do not export or install this candidate.
R38 investigates the transform order and the actual shared mesh seam; R37's
source-preservation checks did not check alignment after independent rotation.

2026-10-01. The author requests the native shooting coverage and a preview,
after confirming that high/low pose extensions are unnecessary for now.

## Edit contract

Use the current R36 upper-body shot, R28 standing horse samples and R35 moving
horse samples. Preserve their original hands, source meshes, materials, gear and
separate accepted rest/attentive files. Only change the offline preview's layer
membership and shared pivot. No scene saves, production atlas packing or game
installation. R36 is a candidate with recorded contacts, not a motion-quality
reference. The native Horse Archer code/assets document the layer convention;
the horse gait retains the human-authored CC0 source described in R35.

Render current horse, eyes, saddle/blanket, harness, reins, legs, lower skirt and
hip quiver in the lower layer. Render torso, hands, bow/string/held arrow and
slung spear in the upper layer. Membership stays consistent across independent
facings. Reuse the existing semantic outfit parts rather than duplicating them.
The original full mesh remains available for the recorded contact diagnostics.

The pelvis was 0.25 m behind the old scene origin. Center **both** layer renders
at the fixed ground point beneath that seated pelvis before heading rotation;
otherwise an independently rotated upper layer orbits away from the saddle.
This preview pivot is not a change to the source model or installed unit scale.

## Review coverage

- All 32 upper shot phases, each rendered in eight aim directions.
- All 32 standing lower samples, each in eight horse headings.
- All 32 gait samples, including native alternate samples, in eight headings.
- Compose 64 heading/aim pairs for standing and another 64 for movement.
- Per-heading GIFs hold that horse heading fixed while showing all eight aims.
  The full 8×8 GIFs use horse rows and aim columns, numbered 1–8.
- Two 1.95-second shots per loop; horse clocks remain independent: 3.2 seconds
  standing and 0.8 seconds moving. GIF 20/30 ms alternation represents 25 ms
  samples with the exact overall duration. These clocks come from static native
  analysis, not a current live-game trace.

Original fist core and digits, neutral mesh/material preservation, per-layer
nonempty selections and lower-body saddle position are checked. Collision counts
are diagnostics: R36 arrow/string contacts are retained and reported as failures.
The native composite cannot certify realistic 135°/180° waist turns. Those views,
the waist seam and equipment occlusion require author review. Shield fitting and
bow deformation remain pending. Sampling one initial clock offset is not proof
of all possible offset combinations. This is **not FINAL or game-ready**.

## Reproduce

From the repository root, using headless Blender 4.4:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/shoot_split_r37.py `
  -Tag br_r37_full
python art/border_rider/candidates/shared_mount/compose_split_r37.py
```

For the initial full-draw fitting check, add `-ScriptArgs --probe` to the Blender
command and `--probe` to composition. Outputs are in
`art/border_rider/review/shoot_split_r37/`; the manifest records actual input
hashes, layer members and sample diagnostics. Raw layers stay local; share the
composed previews. No licensed source model is exported.

## Process lesson

Eight combined rotations do not test independent aiming. Review with one horse
heading fixed and independently varied aim, then repeat all horse headings.
Check the actual existing semantic parts before creating render copies; duplicate
parts can make the upper layer accidentally contain another complete lower body.
Include horse eye meshes with the mount. Test the seated pivot in a full-draw
8×8 sheet before spending time on motion renders.
