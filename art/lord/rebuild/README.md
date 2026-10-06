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

### Not yet checked

- Palm-to-haft grip error.
- Mace and arm against the armour.
- Cloth on the cape (it is skinned, not simulated).
- Native melee timing and slots.
- Sprite export.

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
  - `look_compare/`
- Superseded builds keep `_v1` names.
