# Border Rider upright idles and movement transition — R142

This is a separate **native 3D review**, dated 2026-10-10. No sprite bank,
runtime plugin or game installation is changed. Seven round shield appearances
were approved separately in R141; those source approvals remain intact.

## Author requirement

Keep the spear upright in relaxed and selected/attentive idles. Lower it smoothly
when entering gallop, and raise it when stopping. Slow carry must remain upright
if a separate slow gait is routed later. Forward spear carry belongs to galloping.
This does not add a manual ranged/melee mode or a bow draw/stow animation.

## Complete motion prepared

`entry_gallop_stop_native_receipt.json` describes a 145-frame, 30 fps audition:

| Time | Complete mounted action |
| --- | --- |
| 0.00–0.60 s | Upright relaxed carry |
| 0.60–1.40 s | Horse/rider enter gallop while the whole right arm lowers the spear |
| 1.40–3.00 s | Two cycles of the original complete forward-carry gallop |
| 3.00–3.80 s | Horse/rider decelerate while the right arm raises the spear |
| 3.80–4.80 s | Return to upright relaxed carry |

`attentive_native_receipt.json` describes a separate complete 321-frame selected
idle with the spear upright. Only the older selected idle's level spear posture
is superseded. Approved relaxed carry remains the R137 source.

The source seated/gallop clips include both whole rigs. The source R137 guarded
lift supplies the complete right-arm path, reversed for lowering. It is a local
fitted action, not a claimed library spear-lift donor. All originals remain
hash-pinned in `inputs.json`. Local pose rotations blend with quaternions; a
maximum 1.695 mm native root correction retains the saddle-relative pelvis.
There are no new finger poses, wrist-only moves, stretched limbs, source mesh
edits, equipment socket changes or material changes.

## Evidence and presentation

Build checks cover 289 movement and 641 attentive whole/half phases: original
finger bases, native arm workspace/structure, palm mount, limb lengths and actual
spear intersections with horse, armor, shield and quiver. An independent saved-file
reopen is recorded in `independent_native_verification.json` when completed.
These tests do not replace author playback review.

The cape uses the actual settled upright R137 735-point native seed. It is freshly
baked against keyed mounted surfaces with wind and turbulence zero; native caches
are retained separately from rendered frames. The first movement bake had armor
crossings and is retained as a diagnostic. The isolated `movement2_shot` trial
adds the actual animated armor surface to cloth collision, retaining the original
collision hulls and all old source/bake files. It has zero measured crossings
with armor, arms, horse, spear, quiver and shield over all 176 checked review/hold
frames. The attentive bake also has zero crossings over its 352 checked frames.
The exact review sources are `movement2_shot_receipt.json` and
`attentive_shot_receipt.json`. These are numerical clearance results, not author
approval. No sprite masking or nearest-normal projection is used.

Native Cycles previews use the existing hoplite-b lighting/materials, fixed full
horse cameras, and a neutral grey layout background. Camera-ray visibility
explicitly excludes original/collision meshes even when animated hide flags reset.
PNG frame hashes, complete GIF timing and decoded phase sheets are recorded in
the render/layout manifests. Cloth loop joins are not yet certified by this round.

## Reproduce headlessly

From the repository root, use the existing hidden, BelowNormal Blender wrapper:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/spear_movement_transition_r142/prepare_native.py -Tag br_r142_native -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/spear_movement_transition_r142/cape_stage.py -ScriptArgs entry_gallop_stop -Tag br_r142_movement_cape -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/spear_movement_transition_r142/cape_stage.py -ScriptArgs attentive -Tag br_r142_attentive_cape -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/spear_movement_transition_r142/cape_actual_armor_trial.py -ScriptArgs entry_gallop_stop -Tag br_r142_actual_armor -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/spear_movement_transition_r142/verify_native.py -Tag br_r142_reopen -TimeoutSec 1800
```

Builders refuse to replace existing native candidates/seeds/trial receipts. Preserve
prior outputs before a new revision. Source `.blend` files listed by `inputs.json`
are required; a code checkout alone is not a substitute for those pinned models.
Rendering accepts an explicit receipt shot as its third argument; composition uses
the matching render manifest. Run one Blender job at a time. No game or desktop
launch is necessary for this review.

## Still open

- Author verdict on the actual complete changed motion.
- Cloth endpoint/loop joins at arbitrary gait-entry and cancellation phases.
- Shared, identity-guarded runtime transition clock for both sprite layers; selected
  and unselected stops, interruption by attacks/shots/deaths, cancellation and turns.
- Independent slow gait routing, if the game supplies distinct slow movement.
- All final facings, six horse coats/seven shield patterns, sprite export and live QA.
- The separately tracked failed shooting-layer duplication and back-carried spear.

`BRIEF.md` records the current direct-to-riding route that causes the reported snap.
No assumption is made that the engine has an unused stock transition bank.
