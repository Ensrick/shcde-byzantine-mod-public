# Border Rider R64 — bow flex and shooting arrowhead

Author, 2026-10-03: “That's good” accepts the shown R63 outward arm/shield
correction; it does not approve all mounted actions or the equipment defects.
Current correction: recognizable thicker arrowhead and substantially more bow
bending instead of a stretching string. The author corrected the R64 bow shape
on 2026-10-03: its concave/recurved parts must become convex under draw. The bow
profile is superseded by `../bow_unroll_r65/README.md`; arrowhead is preserved
there. No production export or installation.

## Edit contract

Replay the exact approved 32 R63 poses and the final 5.5 cm proximal shield
fitting. Change only the shooting arrowhead and its metal material, the private
bow's working-limb coordinates, and the dependent string. Preserve original
fists, every body-bone transform, horse, shield, mounted gear, UVs, materials
outside the new arrowhead, draw-hand target, shot timing and source files.
No production atlas export, game launch, UI input or installation.

The shaft and fletching stay unchanged. The old 70 mm iron “head” was a
constant-radius closed tube, hence blunt at its end. The replacement has a
point, a double bevel/central ridge, a short socket and 44 mm maximum width
(previous 32 mm), while retaining the 800 mm complete arrow length.

## Bow method and references

Human-authored bow geometry: Recurve Bow by formidabelt; local native cavalry
conversion in `art/shared_gear/recurve_bow/`. Original private licensed asset
and metadata are unchanged; no native licensed mesh is redistributed here.
Body/fist source: Quaternius. R63 is a preservation checkpoint with scoped
author acceptance, not a published motion-quality benchmark.

The existing string went from about 1.048 m braced to 1.333 m at full draw,
roughly 27% longer, while the bow geometry stayed rigid. The correction keeps
the grip/bindings fixed and rotates successive centerline segments across the
working limbs, preserving their arc length and transporting the cross sections.
The stiff recurved ends retain their shape while rotating with the working limb.
The tip nocks and sampled belly/string contacts receive the same deformation.
A bounded scalar solve finds the limb bend compatible with the unchanged draw
hand and a constant string length. Only nocked phases load the string; after
release, the string remains braced instead of being pulled by the returning hand.

This is an artistic geometric constraint, not an elastica force solution or
dynamic simulation. No claim of historically measured bow stiffness/recoil.
Published physical references used for the relationships, not copied geometry:

- [Tiermas, The limb deformation of the compound bow (2016)](https://link.springer.com/article/10.1007/s11012-016-0485-0): inextensible limb curves and distributed bending, including conventional/recurved profiles. Its force solver is not implemented here.
- [Fundamentals of the Design of Olympic Recurve Bows](https://www.ocf.berkeley.edu/~archery/wp-content/uploads/docs/recurve-fundamentals.pdf), pp. 4–6 and 9–10: working-recurve geometry/draw and string contact. Modern Olympic equipment is qualitative reference, not this historical loadout.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/render_bow_flex_r64.py -Tag br_r64_review -TimeoutSec 1200
```

Run `compose_bow_flex_r64.py` with the bundled Python/Pillow afterwards.
For actual GAME_PPM side/quarter samples, run `readability_bow_r64.py` with the
same Blender invocation after the full receipt exists, then rerun the compositor.
Native renders and original private inputs stay local; scripts and small review
receipts/images are the reviewable record. Use `--probe` for six critical phases
before producing the complete review. Production export needs author acceptance.

## Checks and review

Fresh full review completed: 32 native action poses, four complete camera
sequences, 32 real GAME_PPM full-mount images, six equipment isolation views and
one exact fixed-camera before comparison (167 native PNGs). The GIFs retain
the original 39-entry shot table, 50 ms/update, 1.95 seconds. No image-generated
intermediates, body refitting, desktop input or sprite deployment.

Checks across all 32 actual poses:

- Approved R63 body-pose matrix difference: exactly zero.
- Original source rigid-fist coordinate difference: at most 2.14 micrometres.
- Source native bow coordinates unchanged; six protected body/hand/horse/shield
  geometry/UV/material-mapping fingerprints preserved. Node materials preserved
  (the new arrowhead steel is separate), as are immutable source-file hashes.
- Arrow shaft and feather vertices selected by non-head material: exact match.
- Grip/binding coordinate change: zero. Working-limb centerline arc-length error
  below 6e-16 m; this measures the centerline, not arbitrary surface-edge strain.
- Maximum additional working-limb rotation: 27.72 degrees; tip travel 15.54 cm.
- Bowstring length: 1.047629779 m, maximum error 2.08e-8 m across the keys.
- Sampled actual shield surface pairs: zero against bow, string, held arrow,
  upper garment and horse in all 32 phases. This does not certify continuous
  contact or every other equipment pair.

Opened and inspected all four complete phase sheets plus exact equipment
comparison and full-draw close side/quarter images. Draw bends the working limbs;
release returns them to brace; recovery no longer redraws the string. The steel
arrowhead now tapers to a point rather than ending in a flat cap. Sequence
inspection is not represented as real-time GIF playback.

Additional native side/quarter readability proof is recorded separately in
`readability_receipt.json`. Its real 57.37 px/m samples are not an installed atlas;
author and in-game acceptance remain pending. Scope is still one stationary
horse/relative-aim action; moving gait, other independent aim headings, mantle
integration and production export remain separate work.

Opened the actual native side/quarter samples and labeled native/2x sheet after
composition. The arrowhead remains a small pointed steel mark at game scale;
the wider head is visible in side view, while direct-front projection obscures
its silhouette. These are six additional PNGs, for 173 total native images.
