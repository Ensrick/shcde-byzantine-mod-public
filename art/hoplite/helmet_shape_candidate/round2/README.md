# Convex, snugger crown — round 2

**Approved**, "That's good", 2026-09-30; source/package `7295f87`. Subsequent
question about the front mail bib is separate from this helmet greenlight.

Author correction: "More of a convex look ... like a curve ... Tighten the
helmet a bit too, it seems a bit big and loose." Round 1 (`ed62506`) is retained
as a checkpoint and superseded appearance proposal, not an approval.

Build from the approved bearded source, never from a repeatedly scaled result.
Only the 353 iron crown vertices (including its separate 32-vertex seam) move.
The other 453 vertices, including band
and mail, remain exact. Source hashes and recipe are in `manifest.json`.

The analytic radial silhouette is
`r(t) = r_tip + (r_base-r_tip)*(1-t^1.8) + 0.040*t*(1-t)^5`
for normalized height t in [0,1]; depth uses the original base aspect ratio.
Its second derivative is negative above the seat: the crown bows outward
smoothly as it narrows into the point. There is no round-1 flare/easing ledge.
The lower polynomial arc adds at most 2.7 mm of smooth skull room, avoiding
the skin sliver seen in an internal curve-only trial. Crown width and depth
are about 3% narrower than round 1. The tip is 10 mm above the original rather
than round 1's 15 mm. The original brow band already contacts the head; trial
whole-shell radial shrinkage added skin crossings, so its fit stays fixed.
The separate crown seam gains 1 mm of radial room to clear six inherited
skin contacts. Its height, band geometry and band seat remain fixed.

UVs, topology, materials, skin/masks, rig, beard and accepted motions remain
intact. The independent saved-model audit compares the protected helmet
vertices and structure directly with the imported original source mesh, plus
the other-object fingerprint. Across 32 run phase/halfway poses there are zero
beard/helmet pairs and zero full/masked head-crown pairs. Six inherited
lower-boundary contacts are removed. The sampled full-skull ellipse margin is
9.15 mm, not exact surface clearance. Coverage excludes other action poses.

Review in `../../review/helmet_shape_round2_2026-09-30/`: matched round 1 versus
round 2 head views and eight native facings, same pose/materials/lights. The
shield is hidden only in close head diagnostics. Helmet appearance is approved.
No full atlas, runtime variety or game installation occurs in this round.
