# Separate shield and sword adjustment idles R2

Author rejected the smooth combined R1: “a little more jerky, like he's
adjusting. Slightly bigger more jerky human motion. Two separate ones. one for
the shield and one for the sword”. The earlier scene/media/receipts remain
unchanged; FAILED_BASELINE.json pins them. Idle motion remains unapproved.

This correction creates two separate three-second returning native actions:
shield and sword. A quick lift is checked by a small drop and second tug,
held briefly, then settled. Continuous poses are sampled at half frames and
rendered at native30fps; jerkiness comes from short acceleration/deceleration
bursts and pauses, with no frame skipping or discontinuous pose cuts.

The source is the quiet current-look candidate
`art/varangian/review/sword_relaxed_idle_r1/candidate.blend`, SHA256
`f6eee937cd17293d72211dc9f5b4338623f4d47991b3fedaab9b7d7439ac3648`.
This is a preservation checkpoint, not an author-approved idle animation.
The approved weapon-only longitudinal mount and original hands/wrists/digits
remain unchanged. Upper/lower arm motion, supporting waist lean/turn and head
response are allowed. The inactive arm's local pose stays quiet. Grounded
native guarded legs, geometry/UV/weights/material slots, rest and control modes
are protected. Approved source scenes and game installation remain untouched.

The human-authored Quaternius CC0 UAL1 quiet breathing foundation and previously
inspected UAL2 quiet shield coordination remain reference context. Source assets
and original audition receipts are recorded in SOURCE_REFERENCE_RECEIPT.json;
these sharper equipped adjustments are authored additive movements, not direct
donor retargets. Unequipped donor clips do not prove actual equipment contacts.

Builders/validators accept `-- shield` or `-- sword` as final Blender arguments.
`build.py`, `check.py`, `proof.py`, `render.py`, `package.py`, `encode.py` create
isolated output under `review/sword_adjustment_idles_r2/<action>`. The saved
validator measures181 half-frame poses, actual right-hand skin, original grasp
and prop mounts, native leg controls/feet, and actual named triangle contacts.
`timing_regression.py` compares the rejected saved baseline with both candidates,
requiring two separate arm adjustments with larger/faster forearm excursions and
no increase in sampled torso/backing shield contacts or new cloak contact.
These action-specific measurements do not certify human naturalness.

All90native frames per game/quarter/side view and separately labelled equipped
and unobstructed full-arm proofs must be visually inspected before presentation.
REVIEW_RECEIPT.json and VISUAL_REVIEW.json record actual inspection and media hashes.

Limits: original pommel/backing and shield/armor fitting remain OPEN. Actual
surface sampling does not establish containment/continuous collision clearance.
Arm motion has no calibrated clinical anatomy certificate; the original wrist
and digit poses are preserved instead. The fitted cloak follows the chest
kinematically, with no fresh Cloth physics. Shader/image pixel payloads are not
independently hashed by this scoped validator. Feet/pelvis stay planted, with no
stepping or moving-pelvis weight transfer. No sprite export, installation, runtime,
game/desktop action or automatic author approval.
