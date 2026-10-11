# Static head, neck and equipment fit checklist

For the agent making the edit. These are reproducible review gates, not a
request for the author to supply technical instructions.

1. **Freeze the rejected source and define the delta.** Record the native scene,
   hash, frame, loadout, source asset and actual complaint. Name each allowed
   object AND original face/vertex region. Preserve the rejected result. Rebuild
   each audition from the frozen input; never compound scaling or an earlier
   speculative neck edit.

2. **Identify visible anatomy, including visibility decisions.** Inventory
   enabled viewport/render Masks and all geometry modifiers. Measure evaluated
   vertices referenced by real faces; exclude loose legacy vertices. Compare
   masked and complete anatomy in memory. A covered-skin Mask must actually lie
   behind opaque equipment; hair or transparent mail cannot certify coverage.

3. **Prove source regions and axes.** Use asymmetric face/nose and rear views,
   labeled nonempty selections and actual source IDs. Quaternius native Head Y
   is up; the anatomical frame is X, minus native Z, native Y. Height alone does
   not identify a neck: require source-face connectivity, neck width and skin
   influences to exclude arms/upper-chest strips. Record the actual skin cut.

4. **Fit the whole anatomical relationship.** Preserve the full skull and
   original face, use coherent native neck/head controls and verify bone lengths
   and scales. Separate posture, source-surface recovery and local garment fit.
   Recover authored neck faces rather than stretching a cut into a long cone.
   Matching a donor's rest matrices or armor geometry does not prove its current
   head/body posture fits.

5. **Measure the actual receiving opening.** Identify the garment's evaluated
   collar boundary, including welded UV-seam duplicates. Check the entire skin
   cut against that opening: all logical edges and front/back/side sectors,
   radial containment and depth beneath the lip. The local R93 case has 34 skin
   edges, 14 collar nodes and 306 samples across eight sectors. A single nearest
   point or raw bounding-box overlap cannot establish complete coverage.

6. **Audit all equipment surfaces.** Test the complete restored skull against
   opaque shell, actual nasal region, eyes, cloth wrap and every helmet/mail
   component separately. Check actual evaluated geometry, not just raw data or
   the largest connected shell. Record margins, surface intersections, empty
   selections, ray misses and any containment limitations. Local R93's 740 mail
   crossings disappeared after fitting the neck base; no extra mail inflation
   was needed beyond the same proportional kit transform.

7. **Guard geometry AND appearance.** Verify allowed source deltas, protected
   coordinates, topology, UVs, weights, original fists, shaders and packed images.
   Also compare actual decoded corner normals and protected facial directions.
   Exact packed-normal bytes do not guarantee unchanged shading after adjoining
   geometry changes. Inspect native material renders; numeric hashes are not
   an anatomical or visual verdict.

8. **Review uncovered and equipped native views.** Keep cameras, frame, lights,
   materials and team tint fixed for matched comparisons. Open front, both true
   sides, back and useful quarters, plus the full mounted figure. Include a
   complaint-focused view without helmet/mail/equipment concealing the neck.
   Inspect every generated image before showing it to the author.

9. **Save, reopen and review independently.** Reproduce the checks on the actual
   saved candidate and render fresh saved-native evidence. Keep source/code
   hashes, frozen failures, scope and independent reviewer findings. Leave author
   acceptance and untested motion open. R93's zero surface-crossing result is
   factual for the checked static assembly; it does not approve animations,
   game integration or every possible pose.

Evidence for these gates: [audit record](README.md),
`contact_components_fitted_receipt.json`, the collar owner's actual opening and
dense boundary receipts, and the frozen rejected R92 source. Existing numerical
passes are calibration evidence; repeat them on the candidate being reviewed.
