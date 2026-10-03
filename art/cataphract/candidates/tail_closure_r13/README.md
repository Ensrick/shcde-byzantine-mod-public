# Cataphract R13 — close the opening above the tail

Author correction to R12: "That's good, the opening needs to close off above the
tails." Keep the accepted front seam and lower rear opening, close the exposed
upper rump, and retain the approved R11 rider fit. This is a static 3D candidate
for review; no sprites or deployment are changed.

Source: `review/center_seams_r12/_work/cataphract_center_seams_r12.blend`, SHA-256
`81d22672b8da4dda8123694975525f53e7e2f97f2f21e8644ea9888813f7363d`.
That scene remains untouched. The original Kenchoo horse anatomy/rig and Nordwar
Varangian metal maps remain the human-authored shape/material references; see
the R3/R4 and Varangian asset provenance. The R12 checkpoint preserves previous
decisions and does not certify the inherited complete unit or its animations.

## The bounded change

- A narrow fitted lamellar closure spans the existing upper rear parting. It
  reuses the hind armor's **object-linked R4 material**, original UV map name,
  measured left-edge UV gradient and vertical row phase. Do not use the mesh
  datablock's older R3 material: the displayed horse uses an object override.
- The closure follows 18 evaluated `Tail_parting_edges` points on each side,
  across the upper rump. Its edges are fitted to the actual thickened armor.
  A final 2 mm local adjustment clears the remaining side-join triangle crossings
  (60 -> 0). The original armor geometry is not changed or hidden.
- A brown leather arch finishes the top of the tail opening. Proposed opening
  apex is Z 1.242 m, compared with the visible tail hair's Z 1.207056 m top. Side
  ends are Z 1.218 m and the opening remains 100 mm wide below the arch. These
  dimensions are local fitting choices, not author-approved numerical targets.
- The original R12 edge mesh receives a Mask modifier replacing only its upper
  portion with the new arch. Its coordinates, UVs and original weights are kept;
  the lower edging below Z 1.18 m remains exactly fixed after evaluation.

Both new meshes use calibrated native linear horse skinning, following the R12
recipe. Maximum actual modifier calibration error is .000134 mm. No finger,
joint, rider outfit, pose, texture map, original metal shader or team assignment
is changed. The source left-edge UV gradient is measured from original rows
11–13 (about .286205 UV units/m), rather than guessed from an image. The existing
UV island seam does not provide an exact two-sided texture phase match; judge
the join in the actual close-up instead of treating equal shaders as proof of a
perfectly continuous texture.

## Verification

`saved_checks.json` reopens source and candidate and checks actual evaluated
geometry. It preserves 74 original mesh hashes, 2 rigs, 66 materials and all
original object states (allowing only the added trim Mask). The 35 unrelated
visible meshes have zero evaluated drift; the .241040 m saddle gap is unchanged.
The dependent trim's original geometry/UVs/weights and lower evaluated edging
are separately checked, rather than excluded wholesale from preservation.

New geometry has zero tested saved-rest triangle crossings with the horse,
rider outfit, separate limb armor, cloak and original hind armor. Center rays
at Z 1.27, 1.30, 1.34 and 1.38 m hit the closure; rays at 1.19, 1.21 and 1.225 m
stay open for the tail. Eight rigid viewing facings preserve the new meshes'
horse-local shape within about .000245 mm. Those shape checks do not certify the
inherited hind armor's evaluation in all facings (see the R12 diagnostic) or
per-frame contact clearance in motion.

Gait, attack, tail swing, cloak rebake and other loadouts remain untested here.
Author review of R13 is pending. The review renders use Cycles with production
`hoplite-b` lighting; close-ups hide only the cloak to expose the corrected
region, while full mounted views retain it. Only the existing trim's upper region
is newly masked in the saved candidate.

## Reproduce headlessly

Run one Blender 4.4 job at a time, from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/center_seams_r12/_work/cataphract_center_seams_r12.blend -Script art/cataphract/candidates/tail_closure_r13/probe.py -Tag cat_r13_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/center_seams_r12/_work/cataphract_center_seams_r12.blend -Script art/cataphract/candidates/tail_closure_r13/build.py -Tag cat_r13_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/tail_closure_r13/verify.py -Tag cat_r13_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/tail_closure_r13/render.py -Tag cat_r13_review
python art/cataphract/candidates/tail_closure_r13/compose.py
```

Use bundled Python if needed. The source scene must be present locally. Recipes,
receipts and review JPGs are tracked; `_work` scenes and raw frames are ignored.
Render/compose receipts bind the views to the candidate's exact scene hash.

Process lesson: identify the visible tail surface independently of the native
tail bones; their root locations are not interchangeable. Verify that the
upper gap is actually covered and the lower tail space remains open. Also check
the thickened new surface at joins, rather than accepting clearance of control
points alone. These are implemented static safeguards, not an animation solution.
