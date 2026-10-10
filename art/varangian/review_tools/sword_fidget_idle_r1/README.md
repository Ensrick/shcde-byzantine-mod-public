# Sword/shield moving idle R1

Author: “We need some fidgeting and movement idles for the sword and shield.”
One returning four-second equipped loop contains two movement beats: a glance
with a shield-arm adjustment, then a sword-arm resettle with a small torso turn.
The quiet breathing checkpoint is pending, not newly approved by this request.

Source: `review/sword_relaxed_idle_r1/candidate.blend`, SHA256
`f6eee937cd17293d72211dc9f5b4338623f4d47991b3fedaab9b7d7439ac3648`.
The original approved weapon-only orientation, hand/wrist/digit local pose and
actual hand/forearm prop sockets are protected. Upper/lower arms, torso and head
may move; legs, planted feet and existing calibrated guard constraints remain.
All approved scenes remain untouched. There are no geometry/material edits.

Human reference: Quaternius CC0 UAL1 `Idle_Loop` supplies the original breathing
foundation. UAL2 SHA256 `8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`
`Idle_Shield_Loop` was rendered and all16 five-view samples inspected; it shows
quiet torso/arm coordination. The separate `Idle_Shield_Break` was rendered and
all14 five-view samples inspected, but its recoiling body motion was unsuitable
for an ordinary fidget. Sources lack actual equipped shield contact proof.
The added movements are authored additive motion, not a direct donor transfer.
Original source assets, complete source audition frames and receipts remain at
`art/reference_workflow/cases/varangian_fidget_idle_r1_source` and
`art/reference_workflow/cases/varangian_fidget_break_r1_source`.

Two smooth compact movement envelopes return to zero before the loop seam.
The selected R3 adds a small waist turn/lean over fixed feet while retaining
the breathing reference's original upper-spine motion. The failed distributed
turn R1 and subsequent waist-only R2 are preserved; see [INCIDENT.md](INCIDENT.md)
and REGRESSION.json. Actual controlled arm resets traced the cape contact to
left upper-arm motion; R3 halves that excursion while retaining the forearm
adjustment and original wrist/grasp. Peak amplitude probe informs the correction.
This is not a stepping or moving-pelvis weight-transfer animation. Weapon and
shield follow their support bones; wrist and original digits do not get new rolls.
The fitted rest cloak follows the chest kinematically, without fresh Cloth physics.

`build_r3.py` creates the selected scene; earlier builders remain failure evidence.
The saved-scene validator checks241 half-frame samples, actual evaluated grasp,
original rest/native leg guards/feet and sampled named equipment/cloak contacts.
Inherited pommel/backing and shield/armor fitting remain open; a preserved socket
does not establish clearance. No clinical anatomy, containment or continuous
collision certificate is implied. Shader/pixel payloads are not independently
hashed by this validator. Complete120-frame game/quarter/side banks and separately
labelled arm proofs must be inspected before packaging and author review.

Tool preflight observations: routes accepts unit, not an action flag. Reference
rendering refuses unit review output paths; corrected to the dedicated reference
workflow case directory before any donor render. These were read-only argument
validation refusals, with no source/candidate mutation. No failed art is approved.
No sprites, export, install, runtime, game or desktop changes are authorized here.
