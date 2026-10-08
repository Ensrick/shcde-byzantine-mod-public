# Hoplite R34: reset the initial digging pose

**PROPOSED_INITIAL_AUTHOR_PENDING — one static initial stance only.**
V4 independently passes the declared source/contact, frozen NativeGuard and
geometry gates. All five native images were independently reviewed. Author
approval/install are false; B4 is unchanged and U-HOP-02 remains open. No finish,
interpolation, dig/fill cycle, shared-bank approval, export or installation follows.

| Current evidence | SHA-256 |
| --- | --- |
| `out/initial_pose_v4.blend` | `0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e` |
| `out/initial_pose_v4.json` | `3817ffed664cfd420cffb6c91d0bfeaf8b5047e66a465141248ec4766f688d65` |
| `out/inspect_initial_v4_portable.json` | `a0aa2fc199b8b17d39ac1a792bf0a4440688f051ad4216d0a6753d403b137467` |
| `case.json` | `012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61` |

Protected p14 is `../dig_r20/out/key/p14.blend`, SHA-256
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
Original assets/rests/lengths/scales, all 40 finger bases/closed fists, source key
and calibration, planted feet and shield mount remain protected. R33's rejected
forced midpoint/extreme rolled hold is discarded. See [FAILURE_REVIEW.md](FAILURE_REVIEW.md).

The minimum sampled working-haft gap is **9.9077 cm**, meeting the declared
10 cm preference; this does not mean the whole shaft nearly touches the outfit.
V4 holds v3's complete spine03/arms/tool world pose while moving the waist
(−2, −3, −3.0203) cm through original-length spine01/spine02 two-link compensation.
Their rotations change 17.7901°/9.9991° from v3, with original chain bend/reach
preserved. Knees are 35.96°/44.52°. Scalar body parameters alone cannot recreate
this pose: `initial_pose_v4.json` pins the v3 seed, complete basis/world matrices,
`out/waist_compensated_reach.py/json`, near10 receipt and exact basis replay.

Actual blade pitch is 45.0000°, rigid roll 32.5000°; shaft ground ray is 18 cm
right/30 cm forward of the protected left skeletal toe, inside the declared
10–22/10–30 cm rectangle. Edge midpoint is independently inside; edge width is
reported separately. The nominal tip is 0.119999826 m, only 0.174 µm below the
12 cm hover edge and within native position tolerance 20 µm. Raw hover preference
remains **false**, a numerical edge rather than a substantive stance failure.
Actual blade minimum Z is 8.7959 cm; this initial pose does not enter the soil.

Each complete fist uses its declared source-derived shaft-local-Z wood octant;
LH 0° plus 18 cm axial slide, RH +45° at original station. Eight-octant proof/3
passes actual wood geometry (16 vertices/10 faces, 1,018 fist points per hand,
all 40 finger bases unchanged); it does not approve a grip-turn animation.
NativeGuard policy/calibration remain frozen, with 7/7 native and 10/10 structural
regressions. Only the prospectively declared source-constructed tucked-LH task
floor changes 30..95° to −65..95°; frozen NativeGuard ±65° still applies. Raw old
LH supination **RED −41.4432° against [30, 95]** is retained. The inspector's
`unchanged_original_checks_passed_with_explicit_declared_grip_and_prospective_task_rules`
passes; this is not a claim that every old task interval passes unchanged.

Both 33-sample forearm chains and immutable source lowerarm-weight >0.5 skin IDs
have zero NEW closed-cuirass-hull enclosure. Added LH skin is zero; the other
three combined skin/sleeve equipment pairs are zero. LH cloth still has 81
crossing pairs/42 new cloth identities and a visible red/maroon proximal-sleeve
patch; the hunch/bowed helmet and hidden cuff regions need author judgement.
The [independent pixel note](../../review/dig_reset_r34/initial_v4/static_pixel_review.md)
reviews all five native images and preserves these concerns. LH humerus-roll
reserve is about 0.0235°, RH clavicle is near its 8° boundary:
static acceptance supplies no safe-motion or naturalness certificate.

Reopen independently from the repository root, choosing a **new** output name:

```sh
blender -b --factory-startup -P art/hoplite/actions/dig_reset_r34/reference/inspect_initial.py -- --scene art/hoplite/actions/dig_reset_r34/out/initial_pose_v4.blend --params art/hoplite/actions/dig_reset_r34/out/initial_pose_v4.json --scene-sha 0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e --params-sha 3817ffed664cfd420cffb6c91d0bfeaf8b5047e66a465141248ec4766f688d65 --case-sha 012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61 --out art/hoplite/actions/dig_reset_r34/out/inspect_v4_rerun_new.json
```

`prepare_initial_packet.py --version 4 --pixel-note <exact-v4-note>` uses the same
Python environment as `assemble_initial_review.py`. It requires completed checks
and a native-SHA-bound pixel note, refuses an existing packet manifest, and
writes only `../../review/dig_reset_r34/initial_v4/`. An existing board is reused
only after its exact native/case/raw-image bindings match. The actual raw folder
is `out/waist_compensated_review_cpu`; it rendered a byte-identical near10 alias,
not a new v4 rerender. Fifth image comes from `out/grip_v4_review_cpu`. Native/source
inputs and shared trackers stay read-only; prior AD/v3 notes and case pins persist.

Metadata portability is recorded in [metadata_portability.json](metadata_portability.json):
four historical receipt path keys become repository-relative, with zero numerical
or verdict changes. The portable alias SHA is
`9f49a376b95bfd09b0da4078f8292916f0ac63da1c453d068e5e9176b19402ab`.
Active inspector SHA is `0a8087ee1847b17c845914affe4f1a7a4dd76332a7f773c6b8724d8887d494ca`;
the prior inspector is archived in `out/inspect_initial_before_metadata_portability.py`.
The fresh portable recheck above passes the same saved native/case/guard. Raw
render manifests retain provenance records; portable copies enter the packet.
The preparer remains the prior assembly recipe; final sealing uses this fresh
check, and the inspector command above remains the independent rerun procedure.
