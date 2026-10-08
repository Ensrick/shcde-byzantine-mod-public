# Self-audit: borrowing the Varangian cut

Scope: the complete Icon Bearer sword-cut proposal, including occupied standard
hand and native cloth. Preserve the current model, palm attachments, original
fingers, approved source actions and installed cheer/runtime. No game writes.
This review is by the implementing Codex session, not an independent reviewer.

The approved donor is the Varangian R7 horizontal sword cut. Its complete scene
and its matching body checkpoint are hashed separately. Native rest matrices
and bone parents match for all 65 bones. The actual saved Icon body is compared
to the approved complete donor at 181 quarter-frame samples: all 21 copied
body/right-arm bones retain rotations to float precision and exact local
translations. Original fingers and the occupied left arm are checked separately.

Observed failures and corrections:

- R1: raw left-arm basis transport puts the standard below the floor. Native
  segment drift also exists in both original donor scenes (small scale keys).
  R2 restores constant native scales without changing the rest rig or tolerance.
- R2/R3: a 172.88-degree arm turn during recovery. Projecting the spine bone's
  vertical length axis as anatomical forward is the causal fault. R4 transports
  anatomical forward through the posed/rest-relative chest rotation. The actual
  saved R3 fails the continuity guard; R4 passes without widening it. A coupled
  fixed-length arm solve lifts the standard wrist 20cm; the whole original grasp
  orientation and original fingers remain intact. All sampled blade/body and
  blade/standard crossings are zero; the pole stays above the floor.
- R4 cloth: native cape crosses the current helmet and pole. The inherited
  collision set cannot certify a new equipped action. R5 adds actual current
  helmet, torso, belt hanger, standard and sword surfaces, with native parents
  and skinning. Helmet crossings drop to zero, but the cape flares after the turn.
- R6 cloth: constant native air damping 12 and a 10mm standard collision margin
  reduce the flare and remove sampled cape/helmet and cape/standard crossings.
  No cloth geometry filtering, painted flutter, noise or forced recovery.

Coverage: 32 preserved mesh-position hashes, native rest/finger/palm/segment
checks, 301 saved quarter-frame poses and 76 actual equipped integer frames,
complete preparation/strike/follow-through/recovery plus a cloth-settling tail.
Blade/body, blade/standard, blade/cloth, banner/helmet and cape/helmet/pole
crossings are zero at those samples. Residual garment/body/scabbard surface
contacts are retained in `audit.json`; do not describe all garment clearance as
passed. These are sampled triangle intersections, not penetration depth,
containment, continuous collision, clinical joint limits or impact force tests.

The Icon's own blade is retained at its original grip roll. Its actual blade
face differs from delivered tip velocity by mean 12.88/max 17.01 degrees. This
is a measured kinematic cue, not a claim that our sword matches the Varangian's
separately fitted blade exactly. Additional edge-roll fitting can follow review.

Actual review completed on all 76 phase tiles in each quarter, side, rear and
game-camera sheet decoded from the MP4, plus the overview and original rendered
quarter105, side108/109, rear110 and quarter123/160 frames. Preparation, fastest
delivery, return and cloth settling are visible. Media receipts bind these
phases to the exact final scene. This is static phase inspection; full-speed
playback is not claimed. Cloak motion is visibly stronger during delivery and
falls again by recovery, while the remaining garment contacts are still open.

Author art review is pending. No sprite export, mask bank, native timing/joins,
runtime deployment or live acceptance is claimed. Existing I-09 audio and
I-10/other live QA remain separate. Full unit completion remains open.
