# R5: Close Forepart and Centre-Front Neck Closure

**PROPOSED. Static fitting review only.** This supersedes R4's skirt-like forepart
shape, not the unit's complete animation or release approval. Nothing installed.

## Current Direction

See [DESIGN.md](DESIGN.md) for the author's words. The latest clarification means
one line up the centre-front/underside of the neck, continuing the free breast
split. It is not a seam or clasp band encircling the neck. The model has no added
circumferential band. The bridle and reins are equipment, not cloth closures.

The same body construction is used for white/deep-red Templar and quartered
white/deep-blue Jerusalem. The horse hood has no emblem. Rider/flank crosses,
deep dye material nodes, eye/ear/muzzle openings, saddle and weapons are retained.

## Inputs and Reversibility

Baseline: `6e70b30db5ae8ad57f379ea0ffb8d9f44d94b839`.
The hashed R4 scenes are private scratch inputs, never overwritten:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r4/templar-d/templar_neckline_split_r4.blend` | `2ac168b00d4721db590f7bd7548db517816e2fddf8f65c912a210f12ed792eae` |
| `hospitaller-mounted-barding-r4/jerusalem-d/jerusalem_neckline_split_r4.blend` | `5d1bf26bcbeac7419605c5112c79df480cdbb0beaa9228ce8683ef65c0445eea` |

Review candidates are under logical scratch root
`hospitaller-mounted-barding-r5/{templar-e,jerusalem-e}/`. Original R4/R3 meshes
remain in each saved scene as hidden checkpoints. Source geometry, UVs and
weights are checked separately from deliberate visibility changes.

The human-authored horse and tack remain the private composite documented in
[R4](../mounted_barding_r4/README.md). The Kenchoo horse has CC BY-NC-SA
restrictions; this is not an all-CC0 or release-cleared assembly. No Cataphract
armor, generated image or downloaded material was imported in this round.
The existing Templar costume reference was used for shape context only, not
pixels. Our rejected R4 is a matched checkpoint, not a quality benchmark.

## Construction

- Original horse frame: forward -Y, up Z, left +X, metres.
- 3,098 forepart vertices selected from the R4 receipt; fixed eye/ear/muzzle
  openings on the hood, unchanged original rider/horse anatomy and rig.
- The upper shoulder transition reaches its width in the first 38% of body rows.
  The rest hangs almost vertically. Half-width at rows 16/24/32 is 281.864 mm
  versus R4's approximately 365 mm hem. Front Y is -0.850 m below the transition,
  rather than the R4 hem projecting to -1.010 m.
- Upper cloth is fitted to the actual skin envelope with 24 mm rest clearance;
  the original collar-loop coordinates are retained except the centre lip.
  This is one continuous mesh, not a separate collar skirt.
- A 25-vertex ventral centreline is identified from real connected neck edges.
  Its continuation through six upper breast rows has 31 paired lips with a
  2 mm rest gap. Five skin-bound brass clasps bridge that line.
- The original 26 lower breast lip pairs remain independent, with 12 mm gap.
  There are no faces or mesh edges across either split. The closed upper lips
  follow matching skin weights; a physical clasp/cloth closure is **not yet baked**.
- Hood copy: 5,941 source vertices unchanged; only its head Emblem UV is disabled.
  Narrow turned lips follow the centre-front seam only. No circumferential trim.
- The split lower mail lining is rebuilt to the narrower cloth hem.
- Three connected breast-tack islands (476 vertices), covered/cut through by the
  changed garment, are masked on a derived tack copy. The remaining bridle,
  reins, girth and rear tack keep their source coordinates and weights. No new
  breast/collar band in the final E candidate. Source tack remains intact.

## Actual Checks

`verify.py` reopens source and candidate; both styles report:

| Check | Measured |
|---|---|
| Original mesh coordinates/indices/UVs/weights exact | 48 |
| Original rig rest/pose/scale and source world-transform delta | 0 |
| Garment vertices / faces / connected components | 6,798 / 6,616 / 1 |
| Edges with more than two incident faces | 0 |
| Edges across paired seam lips | 0 |
| Closed upper / free lower pairs | 31 / 26 |
| Closed / free rest gap | 2 / 12 mm |
| Unweighted garment vertices | 0 |
| Cloth/body triangle pairs | 0 |
| Cloth/split mail lining triangle pairs | 0 |
| Cloth/clasps triangle pairs | 0 |
| Inherited hood/neck join triangle pairs | 649, unchanged overlap; incomplete fit |
| Retained tack/cloth triangle pairs | 791, unresolved |
| Centre-front rays at Z .55/.70/.85 m | All three clear through lower split |
| Live cloth on new garment | None |

Triangle overlap does not detect all containment. This is not a complete contact
pass: the inherited hood join and retained tack are explicitly unresolved.
No gallop was rebaked for this static fitting round. Clasps, foreleg clearance
through motion, hem lining motion, upper skin attachment and complete mounted
cloth physics require a new native bake and multi-angle action review.

## Review and Reproduction

Blender 5.2 headless; no game/desktop control. Use arguments rather than personal
paths:

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r5/build.py -- $R4Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r5/verify.py -- $R4Source $Candidate $Report
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r4/render.py -- $Candidate $NewRenderOutput
& $Python art/hospitaller/mounted_barding_r5/compose.py $R5Scratch $R4MatchedRender $Downloads $Font
```

Use `jerusalem` and its corresponding hash for that variant. Output directories
must be new. Rendering intentionally reuses the unchanged R4 matched cameras:
Cycles CUDA, 48 samples, inherited sprite lighting and deep native team dye,
Standard/None, exposure0, transparent PNG. Eight views per variant include
front, both true sides, rear, three-quarter, throat detail and both mounted
quarters. Rider/lance are hidden only for construction renders, not in saved
candidate scenes. `compose.py` only lays out/resizes renders, with no paint-over.

Author-facing Downloads sheets, all opened and inspected:

- `Mounted_Crusader_Barding_R5_Centre_Seam.png`
- `Mounted_Crusader_Barding_R5_Comparison.png`
- `Mounted_Crusader_Barding_R5_Turnaround.png`
- `Mounted_Crusader_Barding_R5_Mounted.png`

## What Did Not Work

R4's straight interpolation from a small neck ring to a broad elliptical hem
made a cone/skirt even with zero rest body crossings. Increasing collision
clearance in its F gallop study increased lower contacts (max88 versus E33)
and did not solve the flare. A rest-contact count was not shape approval.

R5 A retained narrower R3 tack but cut through it (1,257 triangle pairs).
B projected tack outward point-by-point: 772 pairs, but pinched the wide band
and distorted bridle pieces. C transported vertices through garment triangle
frames: 1,909 pairs and conspicuous strap distortions. Neither method is used
in the final candidate. D tried an additional fitted breast band; the author's
clarification called for only a centre-front closure, so that addition was
omitted. Final E retains unrelated tack unchanged and masks only three covered
breast islands. The remaining 791 contacts are not claimed fixed.

Lesson: inspect the actual silhouette and garment assembly before another
expensive physics bake. Do not substitute inflated clearance for a close drape,
or add a ring closure when the request is a longitudinal centre-front seam.
