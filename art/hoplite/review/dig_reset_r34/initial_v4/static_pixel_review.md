# R34 v4 — ONE initial hold, independent static review

**Status: PROPOSED; author approval pending. V4 retains the readable bent arms and clears AD's gross LH forearm nesting. Its nearer waist meets the declared maximum haft-gap preference. The substantial head-down hunch and visible LH garment patch remain visual concerns, not resolved by the native pass.**

Reviewed all five actual frame-1 CPU PNGs: right, front34, left and game under `out/waist_compensated_review_cpu/`, plus the lower frontal close-up under `out/grip_v4_review_cpu/`. Both manifests name the original `waist_compensated_reach_near10.blend`, not `initial_pose_v4.blend`. I independently compared their source file bytes with saved v4: they are identical, SHA `0bcf7641…acff8e`. Both manifests bind the current case, and every PNG matches its recorded hash. These are existing native renders of the same bytes, not a claimed rerender of the v4 filename.

This is ONE initial static hold only. The right view hides the back shield diagnostically; the other four views retain it. Full views use a review-only soil disk at z=0, absent from the saved scene and grip close-up. The close-up uses actual mean-hand focus approximately [-0.166857, -0.026776, 0.868729], ortho scale 1.1. No connecting motion, shove, soil load, recovery, future grip transition or author acceptance was assessed.

Compared with reviewed v3, the waist and bent knees sit closer to the shaft while the high/rear RH ready arm, lower LH grasp, head and tool read consistently. The body contours show no obvious new sharp waist fold, collapsing sleeve or lifted boot. Both feet remain planted in a wide stance; the equipped views keep the shield coherent. The LH sleeve forms a visible continuous shoulder-to-cuff-to-hand chain in right/front34/game rather than AD's hand emerging alone at the belt. The close-up shows LH fingers cupping under the lower haft and RH fingers wrapping over the upper haft, with no obvious wrist break or cuff gap. Portions of the hands and shoulder interfaces are still occluded, so these pixels do not certify every contact surface.

The helmet remains bowed substantially over the hands, and front34/game retain a hunched initial setup. A distinct red/maroon triangular patch still interrupts the dark proximal LH sleeve in front34 and the close-up. It is a visible garment issue, not a clean hidden join. The blade points down toward the inside of the left boot and visibly hovers without burial. The actual minimum sampled working-haft gap is now 9.9077 cm, versus v3's 13.5206 cm; the declared 10 cm maximum flag is **true**. This does not mean the whole haft nearly touches the outfit or establishes a relaxed posture.

The raw preferred tip-hover flag remains **false**: nominal tip z=0.119999825954 m is only 0.174 micrometres below the 0.12 m style boundary, well inside the separate 20 micrometre position tolerance. This is not a substantive hover defect. The actual blade's minimum z is 0.087959 m and the separate above-ground refusal passes; no burial is claimed.

The independent inspector freshly reopened `initial_pose_v4.blend` from untouched p14 calibration and passed the declared static checks. Source assets/rest/fingers/feet/shield, exact derived full grasps, frozen NativeGuard, actual shaft/blade checks and stronger source-initialized forearm containment refusals pass; rejected R33 reproduces strict RED. Both forearm chains and selected source skin sets have zero NEW enclosed identities. Native knee flexion is approximately 36°/45°; these numbers describe the changed support stance and do not prove its naturalness. The declared fixed-length waist compensation preserves the v3 upper-body target; its visible result is judged above, separately from fitting receipts.

Declared grasps are LH source orbit 0° with 18 cm axial slide and RH +45° at the original station, with original finger bases and calibration unchanged. The raw original RH full-contact differences remain explicitly reported and match its independently derived declared orbit. Original R26 tucked-LH task supination remains **RED**, -41.443159° against [30°, 95°]. Only that precisely named below-30° floor difference is expected under the predeclared [-65°, 95°] task interval, after every unchanged physical/contact/structural/mesh/containment gate passed. No old solver, source key or physical NativeGuard bound was changed, and no other original failure is waived.

Coverage remains limited: selected LH skin/cuirass crossings are zero, but LH sleeve/cuirass has **81 crossing pairs and 42 new cloth identities** relative to p14; the other three combined arm/equipment pairs are zero. The patch cannot be blanket explained as an inherited source join. RH wrist ellipse is approximately 0.98135, RH source-relative clavicle rotation is at its 8° bound, and LH transported humerus roll is close to its 75° bound. This static pass establishes neither comfort nor useful motion margin. Conservative garment hulls and dominant-weight source selectors are model checks, not watertight anatomy or universal clearance certificates.

## Exact evidence

| Artifact | SHA-256 |
| --- | --- |
| `out/initial_pose_v4.blend` | `0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e` |
| `out/initial_pose_v4.json` | `3817ffed664cfd420cffb6c91d0bfeaf8b5047e66a465141248ec4766f688d65` |
| `case.json` | `012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61` |
| `reference/inspect_initial.py` | `b31276cb00f988398f819d196540d9f71c511ee62ae15512e1a4f6fcaa28634d` |
| `out/inspect_initial_v4_independent.json` | `57150d9fbe90b2e1ce3b82be50c6db604416b4e63dab7eb41612ac3ed605f9f0` |
| `out/waist_compensated_review_cpu/render_manifest.json` | `f4f6434e852a25b122bf8b49321333cc77b14494c17aa985dfbad3396210e56b` |
| `out/grip_v4_review_cpu/render_manifest.json` | `1c0997db8760517e1af53c0bbc8ed0087e593f5f009de93d2fe1019a6dc3e8c9` |
| `out/waist_compensated_review_cpu/right/f00001.png` | `a45b0e98a4cfaf565d9dfa4d08b0eedfb850de4bcff3f28db1c6bac3687b5579` |
| `out/waist_compensated_review_cpu/front34/f00001.png` | `a4cc5e5dd2bbebecf2573abdea5a099cbb0120b330ebcd8d28d2048d763bc309` |
| `out/waist_compensated_review_cpu/left/f00001.png` | `d0d4932764822181d6c2caa174f0bad6ab30b95bacac33087b1a54d5a26d38e6` |
| `out/waist_compensated_review_cpu/game/f00001.png` | `310c2362c463f3d8b924986ada5af2daa1e58e789b11e215220c0c598853b74c` |
| `out/grip_v4_review_cpu/front/f00001.png` | `e1d2c03760ccf458fad055e78e6361baa3806aa9c2490a15d014d25bd5e5ac00` |

Table paths are relative to `art/hoplite/actions/dig_reset_r34/`. The inspector pins protected p14 SHA `98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`, immutable grip key SHA `ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6`, and frozen guard/policy/calibration. The source wood/fist proof retains its original case `65cedc…ce875`, with explicit current-case applicability; its historical provenance is not rewritten. AD and v3 notes remain byte-exact in `diagnostic_AD/static_pixel_review.md` (SHA `610703a2…85e7c`) and `diagnostic_v3/static_pixel_review.md` (SHA `76fae789…4df8e`). No scene, source, guard, renderer, game asset or author authority was changed by this review. This scoped v4 receipt is not an approval of a different candidate or animation.
