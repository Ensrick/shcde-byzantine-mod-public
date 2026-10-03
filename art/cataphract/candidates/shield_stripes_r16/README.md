# Cataphract R16 — second shield pattern, straight diagonal stripes

Author reference: `C:/Users/danjo/Downloads/Screenshot 2026-10-03 154252.png`.
Requested white/team-color diagonal stripes, explicitly **not chevrons**.
Only the stripe motif is adapted. The existing shield shape, dimensions, boss,
hardware, texture and arm mounting are retained; the reference's ornamented
border and different outline are not added. Reference hash is in the manifest.
No reference-image pixels are embedded. Historical attribution/license of the
user-supplied screenshot is not established by this art record.

Source is the current accepted shield/seam first-look scene R15, SHA-256
`6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba`.
R13 horse outline and R11 rider fit remain intact. The frozen source is not
overwritten. The R14 chevrons remain intact but hidden in this separate variant.

## Model-space pattern

Use one affine band field across the whole shield: `z + .55*(x-center) - phase`.
There is no absolute value, center-axis mirror or two-sided chevron construction.
Bands descend toward the viewer's right. Proposed period is 70 mm; white occupies
40 mm, team color the remaining 30 mm. These are local fitting choices for
review, not author-approved numerical dimensions.

White patches are clipped against each actual curved paint triangle. Position
and original UV are interpolated together; a 0.3 mm board-local surface offset
avoids depth fighting. Source AO and normal maps remain. The private white
material copies R14's approved first-look paint shader and is explicitly
non-team; the original board's team material remains unchanged. Parent the
paint child directly to the rigid board so it follows the existing shield mount.
Never tint the white merely because its parent carries an object-wide team tag.

## Check/review scope

Saved-file verification preserves all 81 original mesh fingerprints, 2 rigs,
67 original materials and original object states except the old chevron child's
visibility. New rigid paint is tested board-locally over eight viewing rotations.
This does not certify native gait/attack animation or cached cloth.

Production Cycles / `hoplite-b` renders show matched red/blue close-ups of both
patterns plus the new variant in the full mounted outfit. Camera orbits for the
mounted view; actor pose remains unchanged. The comparison is 3D model output,
not generated concept art or retouched sprites. Author appearance verdict is
pending. No sprite masks, atlas, recruitment/editor icon or game install changes.
Runtime variant-pool wiring, heavy armor cloth and deeper team colors remain
separate work.

## Reproduce headlessly

Run one Blender 4.4 job at a time from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend -Script art/cataphract/candidates/shield_stripes_r16/build.py -Tag cat_r16_stripes_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/shield_stripes_r16/_work/cataphract_shield_stripes_r16.blend -Script art/cataphract/candidates/shield_stripes_r16/verify.py -Tag cat_r16_stripes_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_stripes_r16/render.py -Tag cat_r16_stripes_render
python art/cataphract/candidates/shield_stripes_r16/compose.py
```

Use bundled Python for composition if needed. Source and screenshot must exist
locally. Derived scenes and individual frames are ignored; tracked recipes,
receipts and three review JPGs preserve the bounded change and current scope.
