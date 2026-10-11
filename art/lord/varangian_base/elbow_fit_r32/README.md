# R32 Lord elbow connection

This proposal fills the recessed join between the scale sleeves and forearm
armor with two fitted cloth underlayers. It retains the R31 waist improvement.
The original arms, closed hands, rig, poses, materials, existing armor and
animation are unchanged. Author review is pending; no sprites were installed.

## Selected native

`C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_v3/Lord_R32_Exact_Source_Elbow_Patches.blend`

SHA256: `f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6`.
The legacy filename says Exact_Source; the **new underlayer coordinates are
fitted**, while every preexisting R31 object is preserved. See the adjacent
`scope_clarification.json` and the exact frozen addition prescription.

Immutable source: `C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend`,
SHA256 `6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`.

## Why the previous checks missed it

The donor sleeve has open contours around the elbow. Its bounds and average
vertex position do not define a closed, centered tube. Finite coordinates,
constant topology and normalized weights were insufficient to establish a
continuous adjoining surface. Matched true-side views reproduce the defect;
quarter views conceal it. The original CC0 arm supplies a closed section, but
its tunic is too full to copy without fitting beneath the narrower scales.

Three separate trials were rejected and retained: lower-shell Preserve Volume
did not close the gap and added a pointed fold; recentering the existing lower
sleeve worsened measured left elbow coverage; an unfitted source underlayer
closed the opening but protruded through the scales. None is the selected native.

## Bounded construction

The two additions use 297 left / 320 right original-arm vertices and 483 left /
525 right original polygons. Preserve source topology, UVs, named skin weights,
group order and the original deformation binding. Use the existing opaque
brown leather material. The hidden original arm remains hidden.

For each new vertex q, derive shoulder S, elbow E and wrist W from the original
arm rig's rest bone heads in the declared source coordinate space. Choose the
upper segment when dot(q-E, normalize(W-E)) is negative; otherwise choose the
lower segment. Let A be that segment's start and u its normalized direction:

```text
center = A + dot(q - A, u) * u   # unbounded projection; no endpoint clamp
new_q = center + 0.72 * (q - center)
```

Compute afresh from the original coordinates, in float64, then cast once to
float32. Never shrink a previous trial cumulatively. Only these two new cloth
surfaces receive this radial inset; no limb length or existing mesh changes.
An independent source-derived calculation checked all 617 coordinates exactly.
The maximum raw displacement is 21.62 mm.

## Review and evidence

The full native carry walk is rendered from two quarter angles and the left
side: 60 frames per view over the complete two-second action. Root inspected
all 180 frames in nine unscaled contact sheets, all three full figure stills,
and six elbow closeups. The new fabric remains inside the scales and bridges
into the cuff without the rejected tunic bulge. A narrow rear shoulder opening
already present in R31 is outside this elbow correction. The cape remains
hidden for model fitting; a fresh equipped cloth bake follows accepted fitting.

Downloads review: `C:/Users/danjo/Downloads/Lord_Elbow_R32/`. The GIFs retain
the original action timing (60 frames, 2000 ms). `MEDIA.json` verifies every
native render and packaged image. Contact sheets and GIF palette conversion
are presentation only; no image retouch or sprite mask edits were performed.

Fresh native preservation and actual adjoining-surface diagnostics are required
alongside this visual review. `PROPOSED_REVIEW.json`, `VISUAL_REVIEW.json` and
the final audit receipts identify the completed evidence and its limits. An
inclusive triangle-contact count is not penetration depth or collision freedom;
circular ray misses can also occur on the original bent arm. Do not force all
rays to hit by expanding the body. Author acceptance is a separate verdict.

## Reproduction

`donor_fit/README.md` gives the complete source selection and build sequence.
The root addition authority is generated from the independently captured R31
baseline and donor source-subset plan, not from candidate geometry. Saved
candidate checks use a source-first modifier capture, exact raw/static guards,
and all 241 half-frame phases of the native carry walk. Preserve failed audit
folders and frozen helper versions when fixing an audit implementation defect.

Use the checked headless runner with exact native bytes and a fresh output:

```powershell
pwsh -NoProfile -File art/lord/varangian_base/donor_arms_r30/run_checked.ps1 `
  -Scene <saved native> -SourceHash <SHA256> `
  -Script <owned recipe.py> -Out <fresh absolute directory> -Tag <unique tag>
```

`render.py` expects output names ending `__quarter`, `__right_quarter` or
`__left_side`. `package.py <fresh Downloads directory> review_v1` verifies and
packages the three complete views. Frozen helper hashes must remain unchanged
while any audit or render is running. No desktop or game launch is required.

This folder's `.gitattributes` preserves exact recipe/authority bytes. Some
helpers were frozen with CRLF and others with LF; automatic line-ending
conversion would invalidate their hashes. The attribute applies only here.
The isolated commit checks each stored blob against its working bytes.

## Sources

The source Quaternius body remains CC0. Fantasy Scaled armor retains its existing
attribution in `CREDITS.md`; no new licensed asset was introduced.
[Blender 4.4 Armature documentation](https://docs.blender.org/manual/id/4.4/modeling/modifiers/deform/armature.html)
describes Preserve Volume. It does not certify an armor fit: the local saved
geometry and complete motion evidence determine whether a trial is suitable.
