# Mounting Cloak R33

State: **PROPOSED 3D review candidate C**, not installed or author-approved.
X-ORDERS-01 remains open. This is a fresh full mounting bake, not a re-render
of the failed R32 F cache. Only the cape attachment and initial free-garment fit
changed. Original secured mantle, rider/body action, horse, sword/scabbard,
shield, materials and prior scoped R28/R26 approvals are protected.

## Correction

The old broad, spine-only attachment met the body inside the upper arms.
Body-only native isolation reproduces the rapid entry failure; removing object
contacts prevents it, but is not an acceptable final solution. Raising the
cape independently puts it inside the mantle and also fails.

C attaches the 41-point upper edge to the actual rear hem of the moving secured
mantle. Correspondence to the same mantle material points is fixed at entry;
it does not slide along a reparameterized curve. The next row retains its
existing soft pin weights rather than becoming an 82-point rigid strip.
Only 48 additional initial points need radial body/sheathed-sword clearance,
maximum 48.35 mm. The native bake retains all 35 actual equipped contacts,
self collision and inherited constant headwind. There is no post-bake contact
projection. The final display is frozen from the raw native samples.

## Review And Limits

- Full 144-frame native motion; all 144 saved display samples replay within
  1.1 micrometers. All 287 half-frame body/equipment comparisons match exactly.
- Protected 316 original meshes, 109 actions, three rigs, 209 materials and
  47 images match the failed source. UVs, topology and original cloth coordinate
  attribute are preserved. Rendering has no live cloth/collision modifiers.
- Cycles neutral/mask production render: 54 phases, four views, 432 PNGs.
  Both encoded GIFs decoded; every frame opened on all 12 inspection pages.
  Native team-one RGB, exact alpha match, complete silhouette and timing checked.
- The early collapse and retraction are absent in the reviewed C motion.
  Entry hangs normally; cloth moves during the climb and hangs after seating.
- **Not collision-free:** native strict self crossings occur at 30 of 144
  frames, maximum 14 pairs. Maximum stored-rest edge ratio is 2.740, versus
  failed F's 17.303. Brief folds/stretch near leg crossing remain. These metrics
  are improvement evidence, not a calibrated fabric or anatomy certificate.
- Thirteen sampled displayed-surface contact phases retain sheathed-carrier
  crossings at entry, body crossings at frame61 and mantle/sewn-layer contacts.
  Intended hidden seam contacts are not yet separately classified. Containment
  and continuous clearance are not certified.
- Self-audit only. Author visual verdict pending. Dismount, transitions, other
  variants/actions, sprites, runtime and in-game acceptance are not tested here.

GIFs: `Crusader_Mount_R33.gif` and `Crusader_Mount_R33_Rear_Right.gif`, verified
copies in Downloads. Failed R32 files and all trial recipes/receipts remain
unchanged. No accepted preview pointer or installation was overwritten.

## Reproduction

Use Blender 5.2.0 LTS `fbe6228777e7`, with pinned failed F scene and raw sample
hashes in `manifest.json`. Local scratch contains the exact C recipe snapshot;
its file hashes are recorded in `evidence/recipe.json`. Later harness changes
only add argument/input guards and clarify coverage labels, not the C solver.

```text
blender -b -t 2 --python-exit-code 1 --python experiment.py --
  --scene <immutable-F.blend> --samples <immutable-F-native_samples.npz>
  --out <new-private-directory> --frames 144 --modes mantle_bound --freeze-diagnostic
```

`audit.py` reopens source/C and checks preservation/playback/display contacts.
`self_contacts.py` checks all raw frames independently of live physics.
Production render/compose tools are the existing `mount_clearance_r27` helpers;
full-frame decoding is `mount_cloth_r31/decode.py`. `package_evidence.py` records
observations without assigning visual acceptance. Raw scenes/cache/media stay
outside Git; tracked receipts are path-free. See `FAILURE_REVIEW.md` for rejected
hypotheses and the preparation defect in early disposable fitting trials.
