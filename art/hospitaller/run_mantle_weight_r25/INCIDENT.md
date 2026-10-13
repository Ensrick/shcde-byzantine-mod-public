# R25 Run Mantle

X-ORDERS-03 remains OPEN. No sprites, runtime, installation or game changes.

Author2026-10-13: "The mangle is falling off and bunching up around the helmet.
It's turning into a loose scarf. It might need more weight."
This rejects R24H RUN appearance. The alert has not been reviewed.

## Contract

| Requirement | Evidence Required |
| --- | --- |
| Mantle remains a shoulder garment, not a scarf or cuffs | Complete equipped multi-angle motion and author verdict |
| Helmet, shoulder and shield fit | Actual rendered garment identity, scoped contact checks and unobstructed views |
| Original run, head, equipment, colours and frozen cape remain | Fractional source/world-geometry and semantic asset comparison |
| No surprise live physics | Exact raw native samples, saved playback and no enabled live physics |
| Weight is tested independently first | Exact native-stage recipe comparison |
| Starting cloth is valid | No collapsed edges, degenerate triangles or disjoint self-crossings before bake |
| No masked failures | Existing source-input/coverage, remaining contacts and loop debt explicitly retained |

## Preserved Baselines

R24H scene SHA45bc8a542cf0bd4342c97637c2a15127f0cc265e0a5dae0beb26e05e4067914c,
source checkpoint3164b30b29, is rejected for appearance despite sampled selected
crossing counts of zero. R23 raised-head body source and R16 colour approval,
R19 shown walk approval, all older scenes/media and the unreviewed alert remain.
Large local artifacts live in the owned D review folder, not Downloads scratch.

## Findings

1. Mass0.3 to0.6 alone fails appearance. Independent actual pre-bake comparison
   confirms only mass changed. Three matched native-material views at121/186/241
   still expose shoulders and show scarf/cuff bundling. Raw playback and
   protected motion pass their scoped checks; these do not certify drape.
2. Turning off mantle wind at original mass also leaves rolling at186. This
   diagnostic is not a proposed no-wind garment; final headwind remains required.
3. The inherited rest mesh is invalid. R21/E contain3zero-length edges and
   6degenerate triangles. Vertices200/229/741/798 coincide in an interior strip,
   with distinct UVs and graded sewing weights. Welding them would not restore
   the original cloth chart. E has78 disjoint rest-face crossings, including
   4fully hard pairs, with no self-collision exclusion group.
4. Preserved R12 native cloth has the same1425-vertex polygon topology and UVs,
   but0collapsed edges,0degenerate triangles and0self-crossings. Its attachment
   inverse differs from E. Literal local copying is invalid; map the chart
   through current inverse times source world matrix at the recorded pose.
5. Independent normal-projection fitting at the starting run pose cannot meet
   the unchanged0.2 displacement guard for this clean chart. Both E forearm
   hulls and D actual skin trials stop before baking. Their logs/helper versions
   remain preserved; no guard was widened.

Invalid rest geometry is a definite input defect, not by itself proof of the
sole cause of rolling. Zero target intersections missed the visible failure
because uncovered shoulders can be numerically clear.

## Initialization Candidate

Initialize clean R12 cloth on the preserved R16 relaxed pose, using current
sewing weights, UVs, materials and attachment. Transition to the run over the
first60 settling frames, then capture native241..481 against original run1..241.
Rebuild actual closed skin and equipment tracks on this warm-up, with exact
relative half-phase weights. Mass, headwind and final body motion are unchanged.

The first preparer is invalidated: it disabled Cloth too late and retained
inapplicable old warm-up metadata. It was stopped before promotion; its source
and log are preserved. Corrected startup2 disables all Cloth before pose sampling,
frees the cache, uses the actual241 endpoint and checks481 evaluated half phases.
Measured body/gear world drift1.549720764e-6 is below the unchanged2e-6 gate.
Starting raw cloth has0collapsed/degenerate/self-crossed faces, minimum edge
0.020661; actual body and board crossings are0. These initial contacts cover
body/board only, not every worn part or containment.

The preparer's `original_run_restored_for_output` field is recipe intent,
not proof from its native stage. Frozen-output preservation is established only
by the separate final source audit. Original pre-roll-repeat gates do not apply
to a deliberate relaxed startup; `input_capture.py` instead tests the actual
captured inputs against the restored original action.

## Review State

Fresh native bake and rendered appearance are still pending. No correction,
author approval, full-bank acceptance or game verification is inferred from
the startup checks. Final results belong in manifest.json and review_notes.json.

Second review: /root/run_cloth_review. Configuration comparison, invalid-rest
findings and corrected preparation/readback semantics were reviewed independently;
rendered appearance remains parent self-review plus pending author verdict.
