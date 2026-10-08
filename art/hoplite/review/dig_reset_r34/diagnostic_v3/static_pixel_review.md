# R34 saved v3 initial hold — independent static review

**Status: PROPOSED, author review pending. The saved v3 baseline resolves AD's gross LH forearm disappearance, but it is not a completed close-body fit or a naturalness guarantee. The pronounced forward hunch, visible LH sleeve patch and unmet haft-gap preference remain candid limitations.**

Reviewed all five actual native CPU PNGs at frame 1: right, front34, left and game full views, plus the lower frontal grip close-up. Both render manifests bind the exact saved v3 scene and current case, and every recorded image hash matches its PNG. This is ONE initial static hold only; no destination, connecting motion, shove, recovery or future grip transition was reviewed. The right arm view hides the back shield diagnostically; the other four images retain it. Full views include a review-only soil disk at z=0, absent from the saved scene and grip close-up. The close camera uses the actual mean saved hand focus, approximately [-0.166857, -0.026776, 0.868729], with ortho scale 1.1.

The LH dark forearm sleeve now forms a readable shoulder-to-cuff-to-hand chain in the right, front34 and game views. It no longer emerges as just a hand at the belt behind the cuirass. The RH rear/raised elbow reads as a bent ready arm, with continuous sleeve contours rather than an obvious separated shoulder or broken wrist. The close-up shows the LH fingers cupping underneath the lower haft and the RH fingers wrapping over the upper haft. Portions of the hands remain sleeve/shaft-occluded; these pixels alone do not certify all contact surfaces. Both boots read planted in a wide bent-knee stance; the equipped views keep the back shield coherent. The blade visibly hovers while pointing down near the inside of the left boot, without burial.

The body is substantially hunched forward, with the helmet bowed over the hands, especially in front34/game and the close-up. This is a forceful-looking setup, but it does not establish an upright or relaxed initial hold. A distinct red/maroon triangular garment patch interrupts the dark LH proximal sleeve in front34 and the close-up. It must not be described as a clean, fully hidden join. The shaft crosses near the torso in projection, but its native working-surface gap is 13.5206 cm, exceeding the declared 10 cm preference; that preference is **false**. The preferred initial tip-hover band is also **false**, although the blade remains above the ground. These style findings remain unresolved by the mechanical pass.

The independent inspector reopened the exact saved native scene and passed the declared static checks, including the unchanged strict NativeGuard, original model/rest/fingers/feet/shield checks, derived complete grasps, actual shaft/blade clearance and the stronger source-initialized forearm containment refusal. Rejected R33 reproduces strict RED. Both forearm chains and selected source skin sets have zero NEW enclosed identities. Declared contacts are LH source orbital turn 0° with an 18 cm axial slide, and RH +45° with its original axial station. The raw original RH full-contact position/rotation differences remain explicitly reported and match that declared orbit; all source finger bases and source calibration remain immutable.

The original R26 tucked-LH task interval is explicitly **RED**, not relabeled PASS: `original_arm_supination`, selection `l`, measures -41.443145° against [30°, 95°]. Only this precisely named lower-floor difference is an expected prospective change under the predeclared [-65°, 95°] task interval, after every unchanged physical/contact/structural/mesh/containment gate passed. The original source-initialized NativeGuard physical supination bound and wrist ellipse are unchanged. No other original failure is waived.

Mesh coverage must be stated exactly: selected LH skin/cuirass crossings are zero, but LH sleeve/cuirass has **81 crossing pairs and 42 new cloth identities** relative to p14. The other three combined arm/equipment pairs are zero. The visible sleeve patch cannot be blanket explained as an inherited source join. RH wrist ellipse is approximately 0.98135, RH source-relative clavicle rotation is at its 8° bound, and LH transported humerus roll is close to its 75° bound; static compliance does not establish comfortable motion margin. Conservative garment hulls and dominant-weight source selectors are model checks, not watertight anatomy or a universal clearance certificate.

## Exact evidence

| Artifact | SHA-256 |
| --- | --- |
| `out/initial_pose_v3.blend` | `76c1315c225340ffb54aeb19f0bab51df9e4e3703539e928b577f3a54b91d44f` |
| `out/initial_pose_v3.json` | `2623823408f64c55f7118b435ea98b5ee1cbbb0ca755f6834e1b072c225e527f` |
| `case.json` | `012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61` |
| `reference/inspect_initial.py` | `b31276cb00f988398f819d196540d9f71c511ee62ae15512e1a4f6fcaa28634d` |
| `out/inspect_initial_v3_independent.json` | `457e67ed7eafd1196ced0ae24cd43bd7e05e21f481776bc51dc008cb676021df` |
| `out/initial_v3_review_cpu/render_manifest.json` | `06652d3fdfdef7b2501001c9c7f632c532709d3a5f369da7d2624b1bb2112f7f` |
| `out/grip_v3_review_cpu/render_manifest.json` | `566e07c70842fb84cb815633e4450d1d10a415a592c6c4ae23435d2c0b4a6363` |
| `out/initial_v3_review_cpu/right/f00001.png` | `aca7b4df654e596f0ccc3d319472d6d6acbc01343b3c5163b53cc69eac96d8a8` |
| `out/initial_v3_review_cpu/front34/f00001.png` | `129d3299be8500ac73e96278b9c7bfef95cd1b9c92b555184bcffe3a8b81aef8` |
| `out/initial_v3_review_cpu/left/f00001.png` | `e9425e23929265e91caa1bfe800dd317f439f987da2cf58ea1c0a5b3591927b8` |
| `out/initial_v3_review_cpu/game/f00001.png` | `6804c796aad0724739d22c98cb2c984ac98f37eccb4456a22dd3ec2fee91faf8` |
| `out/grip_v3_review_cpu/front/f00001.png` | `4b4585c36d0a650ef4ef179a855a154dbfe0f8a7e86122b50f057a10cc44ac35` |

Table paths are relative to `art/hoplite/actions/dig_reset_r34/`. Original p14 SHA `98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4` and grip key SHA `ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6` are pinned by the inspector. Frozen wood/fist proof retains its original case `65cedc…ce875`; explicit applicability lists subsequent permitted target, containment and prospective task changes without relabeling its historical provenance. AD's rejection note remains byte-exact in `diagnostic_AD/static_pixel_review.md` (SHA `610703a2235b853199b3aa4807510a6dd3fbd4f62e26eb91704ab268d1d85e7c`). No source, scene, guard, renderer, game asset or author authority was changed by this review. This note does not approve another body-translation trial or candidate hash.
