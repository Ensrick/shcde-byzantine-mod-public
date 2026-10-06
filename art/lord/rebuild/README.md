# Lord rebuilt on the shared Quaternius base (Claude, 2026-10-05)

State: **PROPOSED**. Author review pending. No sprites, no export, no install. Issue: ISSUES.md L-01.

Author decision 2026-10-05 (DESIGN.md, 1396b401): keep every Lord asset, scrap all Lord animation,
and rebuild him the way the working units are built, so that animations transfer between units.

## What was wrong with the old Lord (research 2026-10-05)

He started from the same shared base as every other unit
(`shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`).
Later rounds layered changes on top:

- **R5:** a 13.6% Z-only height stretch applied after skinning (`model_edits/stature_r5.py`).
  Every solver had to map points through it.
- **R7/R8:** 18 extra arm control bones with tight limits drove his arms through constraints, so
  ordinary animation clips could not move them. R16 then sealed those limits.
- **Single-pose fits:** pre-armature bind corrections, post-skinning offsets, a frozen Boolean
  jacket, and torso armour held rigid on one bone.

His 65 standard bones were never changed: their rest matrices equal the shared base's exactly
(`inventory.py`). The archive of R1-R23 stays in `animation_review/` and on
`D:/CodexArtBackups/`; it is not a base.

## Rebuild

| Step | Script | Result |
|---|---|---|
| 1. Bake the approved look | `extract_assets.py` on the R20 review scene | 32 pieces in the base rest pose, rig at REST, every "stature" modifier off. The R43 cape and every piece fitted directly on the stretched body are un-stretched with the R5 inverse: the R14 torso armour, belt, buckle and waist cushion, and the R42 clasp parts. Library on D: |
| 2. Build | `build_lord.py` on the shared base | Spearman gear removed. The pieces are skinned the standard way (`gear_kit.transfer_weights`, 4 influences) from the matching clean base body part. Torso armour, belt, clasp and cape are skinned from the body only, with arm influence removed. The helmet is rigid on Head, with its texture frame. The figure is uniformly scaled ×1.112 on `Shared_Humanoid_Height` to the R5 overall height. Rig: **65 bones, 0 constraints** |
| 3. Motions from other units | `transfer_motion.py` (`bones`, `extract`, `apply`) | The source pose is read from evaluated standard-bone matrices relative to their standard parents, as in the Sentinel R53 transfer. The rest match is checked. The mace sits on the source weapon's haft line, butt to butt, at its approved absolute size |
| Review | `render_review.py`, `package_review.py` | Eevee, four views, 15 fps GIFs, contact sheet |

## Author correction 2026-10-05: armour fit

The author on the first rebuild: "the torso and shoulder [pieces] are clipping with his head",
then "Even the belt and mid section are off by quite a bit."

- **Cause.** The R14 torso armour, belt, buckle and waist cushion, and the R42 clasp parts, were
  fitted directly onto the stretched body, with no stretch modifier of their own. Turning the
  stretch off did not move them, so they sat about 13% too high (cuirass top 1.57 m against the
  jacket's 1.40 m).
- **Fix.** They now get the same inverse mapping (cuirass top 1.39 m).
- **Check.** `compare_look.py` renders the approved R20 Lord and the rebuilt Lord at REST with
  the same lights and cameras (`D:/CodexArtBackups/lord-rebuild/look_compare/`). They match in
  all four views.
- **Remaining difference.** The uniform scale gives a slightly shorter torso relative to the
  head than R5's stretch.

## First motion: the Varangian's overhead chop

- **Source.** `varangian/review/danish_overhead_extension_r9/Varangian_Overhead_R9.blend`,
  action `Varangian_R9_Danish_Overhead_Step_Chop`, frames 0-90.
  - Built from the Quaternius TreeChopping motion.
  - Author on R9: "That should work".
- **Rest match.** The Varangian's standard bones equal the rebuilt Lord's within 7.6e-7 m.
- **Copy accuracy.** The Lord's hand positions equal the source's scaled by 1.112.
- **Mace.** Haft 1.10 m against the axe's 1.38 m, placed butt to butt on the axe's haft line.

### Mace grip (author 2026-10-05)

"Bring the head of the mace up a bit for the rest position, keeping his hand from clipping into
the head." `transfer_motion.py apply` slides the mace along its own haft by one constant amount
for the whole action, so the upper palm stays 7 cm below where the head flares (slide 8.4 cm).

### Not yet checked

- Palm-to-haft grip error.
- Mace and arm against the armour.
- Native melee timing and slots.
- Sprite export.

## Rigged mantle (author 2026-10-06)

The author: "his cape also clips into his torso a lot". Asked to choose between cloth and a
rigged mantle, the author chose "Rigged mantle": no physics, the shoulder parts follow the arms.
Then: "Make sure the mantle is rightly attached and rigged at the right points."

Script: `rig_cape.py` on `Lord_Rebuild_Base.blend` with the R43 A-pose (`pose_r43_apose.json`,
extracted from the R43 scene's `Lord_Model_Review_APose_R13_FlatFeet`).

### Causes found (measured)

- **Wrong drape.** The library took the mantle from the R20 animation scene. That copy is not
  where R43 draped it: 8.5 cm off on average, 4.6 cm low at the shoulders. On the rebuilt body
  the jacket's shoulders covered it. The drape now comes from the R43 scene itself.
- **Bound in the wrong pose.** The R43 drape belongs to R43's A-pose, not the rig's rest pose
  (forearms forward). The mantle is now bound in that A-pose.
- **Pushing tears it.** R43's mantle tucks under the cuirass and jacket edges in places (about
  300 points more than 1 cm under each, in R43 itself). Pushing those points out (first trials)
  tore the mantle into flaps. The fit now only clears points that are deeper than they were in R43.
- **Hollow sleeves.** The sleeves and bracers are two-wall shells, so a nearest-surface test
  flips between the inner and outer wall. Arm pieces now collide only through faces that face
  away from the arm bone.

### How it is rigged

1. R43 drape, mapped like the other pieces (inverse R5 height, then the uniform scale).
2. Carried onto this body: each point keeps its offset from the R43 piece it lay on (the frozen
   R43 cloth collision copies). The cuirass, belt and cushion are identical (gap 0 mm). The
   rebuilt sleeves differ (left 33 mm, right 16 mm on average).
3. Fit (Gaussian-spread pushes, 4, 2 then 1 cm): worst residual 4 mm.
4. **Attachment.** The 67 sewn neck-seam and chest-clasp points of the approved R43 cape are bound
   100% to the chest bone `spine_03`, blending out over 8 cm. The gold clasp, emblem and concealed
   pin are rigid on `spine_03`, so the clasp and the sewn points move as one.
5. **Weights.** Taken from the piece the mantle lies on (cuirass, jacket, sleeves), with no leg
   influence. Upper-arm share capped at 0.5 (the rest goes to the collarbone), smoothed over the
   mantle, 4 influences.
6. The skinning is inverted, so the rig reproduces the fitted drape in the A-pose (error
   0.0003 mm).
7. `KEEP_OUTSIDE`, two Geometry Nodes passes after the Armature modifier, runs on every frame with
   no baking. A point is pushed out of the jacket, arms, sleeves, cuirass, cushion or bracers only
   when the pose takes it deeper than it was at the bind. Its bind-pose movement is 0 mm, because
   the bind depths are measured by the same nodes.
8. The bare arms' faces that R43 had deleted under the sleeves are hidden the same way (face
   attribute `r43_hidden`, a reversible modifier). The jacket is kept whole: hiding its
   R43-deleted faces opened holes at the shoulders once the arms rose.

### Trials that made no visible difference

Upper-arm cap 1.0, seam falloff 3 cm, half the weight smoothing, per-frame reach 10 cm.

### Known remaining

On the overhead raise (frames 30-63) the mantle slides off the top of the raised right shoulder
and some jacket shows there. The jacket's own collar shows inside the mantle's V-neck, as in R43.

Cloth simulation on the rebuild was tried first and abandoned (`cloth_r21_t10.py` rebuild
trials): colliders tangled from frame 1 and pushed the mantle to the wrong side.

### Known differences from the approved R20 look

- The head and helmet scale with the body: the uniform ×1.112 replaces R5's head-preserving
  stretch.
- The rest stance is now the base's.
- The jacket's R19 frozen trim and the R6/R12/R19/R22 arm fits that were off in R20 stay off.

## Files

- Scripts: this folder.
- Scenes, library and review media: `D:/CodexArtBackups/lord-rebuild/`.
  - `Lord_Assets_Rest.blend`
  - `Lord_Rebuild_Base.blend`
  - `Lord_Rebuild_Overhead_Chop.blend`
  - `review_overhead_v3/` (after the armour fix)
  - `Lord_Rebuild_Base_RigCape.blend` and `Lord_Rebuild_Overhead_Chop_RigCape.blend` (rigged mantle)
  - `review_overhead_v4_mantle/`, `closeup_v4/`, `closeup_v4_A/` (rigged mantle)
  - `look_compare/`
- Superseded builds keep `_v1` names.
