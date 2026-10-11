# Walk R19 Correction

X-ORDERS-03 OPEN, headless art only. R18 is author-REJECTED for the current walk.
R16 shown colours remain approved; no other approval is widened or withdrawn.

Author reports: "We need a little more arm swing in there, and the cloak physics
appear to have stopped working. The right arm is going through the cloak. We
lost the headwind?" Then: "The mantle must be clipping badly or getting stuck
behind the shoulder." Also: "We also want the shield up, he's walking shield
lowered". This overrides the previous minor-cloth deferral for these defects.

Baseline: R18 candidate bb6026aaf9de5392fcb82728ec77d80d8c329b84e1518e440512ac49d95c0d7e,
commits b8b779b035/ccd555f5bc, unchanged scene and both Downloads GIFs retained.
R18 has actual frozen native cloth, steady headwind strength 3/no noise and
nonzero cloth contacts. A frozen cache is intended for sprites, not evidence
that visible cloth quality or contact is correct. No game was installed/launched.

## Contract

- More visible, restrained equipped arm swing from the existing human cycle.
- Shield carried raised, same physical left-hand/forearm attachment and helmet clearance.
- Mantle fronts remain on the front of the shoulders; moving arms stay outside cloth.
- Visible steady headwind, no noisy twitching or rigid transported cloak.
- Actual native cloth rebake for changed motion, exact freeze and complete ON/OFF review.
- Original geometry/UV/materials/rest/fingers/native limits and R18 gait preserved.

## Investigation

Inspect actual modifiers, sewn frame, mass-pin weights, contacts and evaluated
surfaces before selecting a correction. Graded support over every free panel
and collider coverage are hypotheses until saved native evidence is collected.
Do not claim wind was missing: baseline receipt explicitly records it enabled.
Keep failed probes and native output; do not lower contact thresholds to hide them.

Numeric evidence is a self-audit, not clinical ROM or author approval. Other
shield fits, locomotion joins, remaining bank and runtime acceptance stay open.

## Local Setup Failure

Cloth A stopped before opening or simulating the scene: the guarded source
wrapper expected one post-modifier restore, but R14 has two (native source and
frozen display). Both contexts now explicitly preserve disabled smoothing.
The failed `cloth_a.log` is retained; it is not a completed cloth candidate.
Cloth B also stopped before scene load: a redundant replacement targeted a
standalone viewport restore absent in R14. It was removed after reading both
actual restore blocks. `cloth_b.log` is retained; neither failure baked cloth.

## Rejected Cloth D

Cloth C/D clears sampled mantle/right-arm crossings (baseline max205, new0) but
the complete 61-phase cloak/gear regression fails on the short sheath (max251).
Sword and right-glove contacts are zero. The new near-zero cape rest support
also produces a nonperiodic fluttering hem. Preserve the native samples, frozen
scene, `catch_d.log`/report and first R19 Downloads pair as failed trial evidence;
do not promote or overwrite them. Inspect actual sheath and seed contacts before
another native bake. Body/raised-shield correction remains unchanged.

Actual diagnostic: sheath has29 vertices/54 triangles, zero boundary or
nonmanifold edges. Cape/sheath raw and visible crossings are both0 at frame1,
but raw38/visible108 at121. Thus a missing collider or intersecting seed is not
established; the crossing develops natively. Next trial changes only cape support
and bending plus the actual sheath's margin/friction; mantle setup/body stay fixed.
No enlarged visual sheath/proxy or simulated-output correction is introduced.

## Current Result

Cloth E/F candidate5e67a8f07eacaafd6758bbe797d6fdfa123df56a54d3683f681283091863c6be:
native mantle samples match rejected D exactly, preserving its right-arm fix.
Actual cape/gear regression is now0 for all four sword parts, right glove and
sheath through61 published phases. Right-mantle baseline max205/new0 through15
sampled phases. Full saved body/gear, exact original gait/grips/assets/limits,
negative rollbacks and raw freeze/clock checks pass. Six-angle complete ON/OFF
revised Downloads GIFs decoded/read back; all twelve chronology sheets opened.
Overall cloth contacts and periodic loop still fail, as detailed in REVIEW_NOTES.
Self-reviewed proposal only; author/full bank/other fits/runtime/game remain OPEN.
