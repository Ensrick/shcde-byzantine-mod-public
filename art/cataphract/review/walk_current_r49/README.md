# R49: walking on the current approved Cataphract equipment

Request: author approved R48 resting idle (“Ok, good. Next animation”). Review
the next locomotion action individually before sprite export. R48 stays approved;
this separate walking candidate is **PROPOSED**, not installed.

## Inputs and permitted changes

The appearance comes from the R43 darker Black Cataphract scene recorded in
`art/horse/kenchoo_coats/darker_black_r43/receipt.json`. It includes the corrected
R35 original mitten fists and neutral shield carry, deeper R36 team colors,
Varangian armor/limbs, current horse barding, saddle and bridle, steel mace and
small-round flower shield. Do not replace this with the old outfit builder.

Append only `Kenchoo_Proof_Walk_Registered` from the private registered horse
proof in `walk_source_check.json`. All 50 rest frames and the parent hierarchy
match exactly (maximum rest-frame error 0). The native Quaternius four-beat walk
was registered to this horse earlier; see `art/horse/README.md` and the proof
builder for that source adaptation. This is not an unrelated humanoid Walk clip,
and no suitable UAL rider clip is claimed.

Allowed changes: complete horse walk playback; seat motion; coordinated rider
torso/neck stabilization driven by the seat and the shared mounted spring.
Preserve every mesh, UV, weight, material, equipment fitting, protected control,
limb basis and original finger pose. A disposable barding skin repair is the
one exception to unchanged candidate weights: remove leg/tail influence from
front/rear horse armor, renormalize trunk weights, and compensate coordinates
through inverse blended skin matrices to retain the exact protected rest fit.
Restore the original coordinates/weights before preservation verification.
Never copy the old mounted donor's broken
hand/arm fittings over the corrected rig. The source files are read only.

## Motion and timing

32 native samples plus the duplicated endpoint, played at 40 updates/s:
**0.8 seconds per complete cycle**. This follows the existing Knight walking
carrier timing and is separate from its faster ordinary canter action. No
runtime unit speed or carrier route is changed here.

Seat follows the actual `Torso2` world delta from the protected resting scene.
The upper body counters seat pitch/roll using the existing `br.STEADY`, with
the native saddle elevation driving `br.absorb_pitch`. Distribute torso change
30/35/35 percent over the three spine joints, matching the shared mounted body
solver. Neck/head keep the approved gaze. Arms, hands, legs and fingers retain
their current bases and move through the connected hierarchy; the real palm
socket carries the mace, the forearm carries the shield, and fitted saddle and
stirrups follow the horse torso. No independently translated wrists or detached
upper body.

## Preview limits

This first gait review uses the current fitted cloak's resting drape, carried
by the chest. Disable its idle-only Cloth evaluation in this disposable process
and restore its flags afterward. Do **not** silently play the old idle physics
cache as walking cloth. New cloak physics, heavy barding response and plume
secondary motion remain separate work after the gait review. Record sampled
surface intersections without treating contacts as a collision-free certificate.
The first complete walk exposed a sharp rear-skirt flare at phases 17–23,
caused by armor inheriting horse limb/tail skin motion. `barding.py` corrects
that binding in the disposable candidate; the leather trim follows its existing
surface attachment. This is explicitly a skinning fix, not a physics bake.
The revised timeline still shows the horse's hind leg entering the rigid armor
in some strides (especially phases 4–8 in side view). The severe flare is fixed,
but the armor must open/respond to the legs through a dedicated collision and
heavy-cloth pass. This candidate is ready for **gait/rider review only**, not
complete walking armor acceptance or sprite export. Do not call its numerical
preservation checks a clearance pass.
Other shields, lance, gilding and horse coats need their own action fitting
checks before variant export.

Two fixed production-material cameras show the full mount: front-right quarter
and right side, 640 square, orthographic scale 3.45, Cycles/hoplite-b lighting.
Review all 32 phases in each view and the loop join; a GIF's first frame is not
a playback review. GIF holds alternate 20/30 milliseconds to represent 40 Hz
on the format's 10 ms clock, summing to the exact 800 ms cycle.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/walk_current_r49/inspect_walk.py -Tag cat_walk_r49_source -TimeoutSec 240
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/walk_current_r49/render.py -Tag cat_walk_r49_verify -TimeoutSec 360 -ScriptArgs @('--verify-only')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/walk_current_r49/render.py -Tag cat_walk_r49_full -TimeoutSec 1800
python art/cataphract/review/walk_current_r49/compose.py
```

Inspect both two-page QA sheets completely. Each rendered image must pass the
actual post-render pose check: assigned Blender actions can otherwise replay
and erase sampled motion. Native horse action is frozen for each pair of
cameras, then reattached before sampling the next phase. The native arm guard
runs at all 33 times. Source hashes, protected limb bases, loop join, original
geometry/UVs/weights/materials and restoration are checked, with real coverage
and pending work in `manifest.json`. Derived media and private source scenes
remain local under the established art source policy.

## Regression lesson

Idle approval alone does not validate a long armor skirt during gait. The first
complete timeline review exposed leg/tail influence that the static pose hid.
Keep the fitted rest surface while limiting long barding to trunk articulation;
then review all walking phases again. Inverse rest-skin compensation avoids
changing the approved shape merely to repair animation weights. Snapshot **all**
vertex group memberships, including non-bone masking groups, and restore them
in their original order. The initial bone-only restore failed the exact mesh
preservation hash; the complete membership restoration passes. That check was
kept strict rather than weakened to conceal restoration drift.
