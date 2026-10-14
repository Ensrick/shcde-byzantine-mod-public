# R103 intake and selection corrections

The R102 native and author-approved hand/pose remain unchanged.

- The first read-only scene rays returned no hits because camera transforms had
  not been updated. `edge_location.json` uses the updated camera and direct actual
  hand/bracer BVHs. The exposed grey edge is original hand surface in front of
  the bracer, near axial stations 19–40 mm. It is not a new grip mesh.
- `proof_a` stopped before editing: the usual `lowerarm_r`/`hand_r` selection was
  empty. `weight_inventory.json` identifies 544 actual face-bearing right-cuff
  vertices by physical wrist bounds, then verifies their dominant deformation
  group is `CAT_R1_ARM_R_Twist`. The revised selection requires exactly those
  544 points and both actual control names; no guessed selection is accepted.
- `weights_a` stopped at import because Blender does not add the script directory
  to Python's path. `weights_b` resolves its own directory explicitly and passed.

These are diagnostic/script failures, not altered or installed assets. Original
logs are preserved. Numeric contacts alone will not establish a good cuff join;
the local native render must show the fit before longer motion checks.

`proof_b` completed with a 4 mm radial-only cuff adjustment, but the native close
render still showed the glove corner. It is not promoted. Its exact delta,
render and logs are preserved. The next trial adds a gradual 10 mm distal lip
extension on the same 544 measured points, keeping the irregular original plated
edge and fade into the unchanged proximal bracer.

`proof_c` reduces the exposed area but still leaves a corner. `proof_d` reduces
actual cuff/hand triangle crossings to38 from87, yet distorts the independent
plated lip into fins. Neither is promoted. The profile projection is unsuitable
for this discontinuous original plated mesh. Keep its original shape instead.

Original R101 restoration contains four points used by the exposed flap:
2216/2220/2221/2682. The mask probe uses their previous native visibility values,
retaining the other76 wrist restorations. `mask_a` stopped before edits because
these actual wrist/thumb-root points have minor original thumb-bone influences
(5.4–18.7%). `hand_point_weights.json` and measured locations identify the real
proximal surface; the revised guard checks the original mask/restoration list,
hand-dominant weights and actual axial/radial wrist bounds, without modifying
any skin weights or fingers. Native appearance must still show a complete grip.

## Further excluded trials and selected method

The four-point mask probe showed an open gap and was rejected. It must not be
used: the original R101 wrist visibility is fully retained in the selected result.
Copied source-cuff overlays/replacements, including face-clipped copies, did not
produce a convincing layered fit. They exposed the original lining or added an
inconsistent cuff. Source-part counts alone did not prove actual rendered coverage.
Simple pullback retained intersections; center-only fitting reached zero reported
crossings but showed a large open gap. Both are excluded. The original files,
logs, exact deltas and native probe images remain in their owned locations.

The selected `fit_join.py` fits the actual existing rim as a coherent surface and
aligns the original cloth underneath. `join_a` stopped on an incorrect raw/rendered
vertex-count assumption for the coat: two original belt Masks remove vertices.
`rejected_join_coat_probe.py` retains that failed recipe. `coat_intake.py` resolves
the actual raw wrist region with masks disabled only for measurement, then restores
them. The initial 1 mm lining allowance improved the local image but increased
fixed-scope whole-hand contact counts from 174 to 204; `native_a` refused to save.
The final 3 mm allowance records 170 against source 174, while bracer contacts 87
become 0. `native_b` passes all 289 source/candidate and 289 saved/reopened phases.

These counts do not certify remaining internal overlaps or actual appearance.
The final native/render receipts and self-review specify that limited coverage;
source R102 remains approved, R103 awaits author verdict, and no sprites/runtime/
game files were changed. Do not repeat the excluded probes as accepted workflows.
