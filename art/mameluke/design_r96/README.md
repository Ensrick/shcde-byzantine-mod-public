# R96 — transfer approved lamellar finishes onto accepted scale armor

This is a static native art candidate for author review. It is not installed,
not author-approved, and not a sprite/action readiness claim.

## Reference and preservation

The author rejected R95 as a match to the approved lamellar appearances. Its
numeric palette reuse and metal-coverage check did not prove visual similarity.
All prior natives, media, receipts and private archives remain available.

The authority for every finish/trim is its actual saved R41 lamellar scene,
verified against `../design_r41/manifest.json`. `lamellar_source_audit.json`
captures the original shader graphs and bindings for all ten references. The
frozen R95 scale scene is the geometry checkpoint: accepted R93 skull/neck,
full fitted scale body/boots, horse, correct shield mount, hands, cloth/team
features and existing action bank.

Only new material graphs and corresponding object material bindings change.
Build checks preserve all meshes/UVs/weights, all object/attachment states,
three rest rigs and poses, 24 actions, existing shaders and packed texture
bytes. These checks run before saving and after reopening the candidate.
The old action bank remains retained, not connected/revalidated on the static
scale carrier. Nothing in this work modifies the shared Cataphract.

## Actual transfer

Helmet, shield and kit-trim materials are appended directly from each actual
R41 reference. Duplicate images are remapped by packed-file SHA; original
packed images are unchanged. The six-role source probe independently captures
30 of the 80 imported graphs; those signatures must match exactly.

Scale body/boots/horse use the reference's actual plate and trim color ramps,
not a retyped palette table. Body wear normalization is taken from the original
lamellar graph. Original scale normal maps and albedo wear remain. The scale
metal regions receive the reference's 0.9 metallic response and zero coat;
body/boot plate roughness uses the actual lamellar noise settings and range,
with its actual trim roughness. Horse plates use the actual saved lamellar
horse roughness and direct wear ramp. Outside the selected regions, original
leather/material response remains.

The silver references still contain their earlier gold trim nodes: their
effective output is converted later by R34. `silver.py` carries that actual
luminance/tint conversion onto the scale ornament regions in ten additional
body/boot copies. All gold bindings/graphs and all geometry/state are verified
identical to the first transfer. `scene_receipt_v2.json` names the final native;
the first-transfer native, receipt and partial frames remain as evidence.
Check the connected final shader output, not a node's historic name, when
transferring future variants. The initial transfer's gold frames and original
reference frames are reused only with exact geometry/graph or source-file
equivalence proof. Its incorrect silver scale frames are excluded.

The body trim region refers to the original Nordwar atlas's chest medallion,
shoulder ornaments, stud strip and isolated engraved shoulder bands. Metallic
ornaments use the original metal map as an additional boundary. Boot trim
uses the original atlas's metallic buckle area. These are shader/UV region
selections, not manually painted sprites, new raster masks or mesh edits.
The native comparison images, not a palette-value assertion, decide whether
the transfer looks correct.

## Reproduce

Use Blender 4.4 headlessly, with scoped user resources. Each job needs a fresh
tag; preserved logs/output are never reused as a successful pass.

```powershell
./art/mameluke/design_r96/run.ps1 -Stage probe -Tag fresh_source_probe
./art/mameluke/design_r96/run.ps1 -Stage build -Tag fresh_transfer
./art/mameluke/design_r96/run.ps1 -Stage silver -Tag fresh_effective_silver
./art/mameluke/design_r96/run.ps1 -Stage preview -Tag fresh_comparison
# Inspect the actual lamellar/scale prototype first.
./art/mameluke/design_r96/run.ps1 -Stage complete -Tag fresh_all_variants
python -X utf8 art/mameluke/design_r96/compose.py
```

Scripts deliberately refuse existing destinations. To replay in the same
checkout, use a new output namespace and receipts, keeping this evidence.
Source paths and hashes are in the receipts; private source assets/licenses
still apply. The detailed recurve is swapped in for rendering only. Its
ownership is captured before rendering and import-owned datablocks removed
after real renders. It is never saved into the candidate or private backup.

Native proof uses production `hoplite-b` lights, Standard color management,
Cycles CPU 12 samples, one worker, frame 1. Both bodies are framed using the
union of actual evaluated face-bearing points. Reference and candidate use
the same camera/resolution/light recipe, while retaining their own original
poses. Square resolution is set before camera verification. Orthographic
projection is vectorized and checked against Blender's own helper; normalized
screen-space error and float32 metric depth error have separate bounds.

Final review contains all ten actual lamellar close-ups, ten scale close-ups
and full mounted views, ten 30-degree game-density proofs, and front/side/back
scale coverage. The prototype's verified frames are reused by SHA. Dark-grey
review sheets composite original native alpha and add labels only. They do
not repaint, tint or repair rendered pixels.

## Failures retained

The first build failed because Blender's library loader replaced the list of
requested names with datablocks. The corrected job passes a separate list.
The first preview's per-vertex helper projection was stopped in its own scoped
headless process before rendering. Vectorized checks then exposed inherited
non-square reference canvas settings and float32 depth precision. Failed
scripts/logs/partial framing are retained separately; current checks use the
actual camera view frame and normalized inverse matrix. These failures did
not change the native model. The first completion wrapper also lacked a scoped
Python import path; its failed script/log are preserved. The subsequent initial
completion job was stopped when the gold/silver assertion exposed the missed
downstream silver conversion, before accepting or delivering its silver frames.

## Next gate

Author verdict on all ten finish/trim appearances. Full teams, horse colors,
loadouts, mounted bow banks and all motion fit still require their established
review/export process before any game integration.
