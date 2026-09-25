# Byzantine spearman animation handoff

The shared spearman is an art assembly, not yet a game unit. Its saved `.blend`
contains two unit-specific actions: `Byzantine_Spear_Guard_Idle` (frames 0–60)
and `Byzantine_Walk_Carry` (frames 0–32). The guard idle takes restrained
relative motion from `Idle_Loop_Shared_Soldier`; frame 16 is the saved standing
pose and frames 0 and 60 close the loop. The builder derives the carry walk
from `Walk_Loop_Shared_Upright`: pelvis and legs follow the
shared walk, the full `spine_01` subtree holds the spear-and-shield carry pose,
and the right forearm raises its hand and spear together by about 5 cm. The
standing pose remains the saved default. Run `validate_saved.py` after edits;
it checks all 61 idle and 33 walk frames for spear-ground clearance and
shield/arm separation.

Frames 0 and 32 have identical bone poses and deformed equipment/garment
positions. The inherited shared walk changes leg speed rather sharply at the
loop boundary, so animation polish should ease that timing while preserving
the closed pose and planted-foot positions. The current action is a useful
carry walk, not a final polished gait.

The source animation library is
`../../shared_humanoid/assets/UAL1_Standard.glb`. It does not contain a
ready-made spear-and-shield attack. A temporary headless pose test found that
an overarm spear strike can clear the torso, padded sleeves, and shield at its
peak, but the transitions cut through the torso and the unmodified donor snaps
to full extension in about two frames. That test was deliberately not imported
into the `.blend`.

| Candidate action | Range | Useful motion | Work still needed |
| --- | --- | --- | --- |
| `Punch_Cross` | 0–24 | Right-hand forward reach for a spear thrust | Retimed windup/recoil, shoulder travel, spear orientation, fixed left shield guard, per-frame clipping check |
| `Idle_Torch_Loop` | 0–30.4 | Possible subtle raised-left-arm guard motion | Refit hand grip and keep shield face forward |
| `Death01` | 0–57.6 | Backward fall to a prone pose | Retarget to shared rig, settle spear and shield, check garment and ground contacts |
| `Hit_Chest`, `Hit_Head` | 0–8, 0–10.4 | Short impact reactions | Keep props attached without intersection |

A headless `Death01` retarget produced a readable backward body fall, but the
equipped result is not usable. Impact begins around frames 24–30; the spear
crosses the ground at frame 25 and reaches 1.53 m below it at worst. By frame
58 the spear remains about 1.04 m below ground, the shield board and boots are
about 0.16 m below, and the shield intersects the torso and arm. The fitted
forearm band starts cutting through the arm by frame 5. A real death action
needs deliberate spear/shield release and settling before impact, death-specific
arm poses, and correction of the prone legs and tunic; the raw donor should not
be added to the saved asset.

The current left forearm band secures the shield visually and clears the arm,
but the left fist does not yet close on the narrow rear grip. Fix the grip and
verify it through idle/walk before using a shield-heavy attack pose. Keep
experiments in a separate derived file until the full action passes frame-by-
frame geometry and visual review. There is no attack, death, sprite export, or
game import in this asset yet.

A headless grip probe tested hand rotation, small forearm moves, and replacement
leather handles. Hand rotation hid or distorted the closed fist; a close-fitting
handle looked like a clip around it, and compact support bars either crossed
the hand or vanished behind it. The saved clean forearm-band attachment is
preferable until the fist pose and handle can be redesigned together. Do not
repeat those isolated pose/handle adjustments as if they were a finished grip.
