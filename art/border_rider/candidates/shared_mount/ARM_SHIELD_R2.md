# R2: shield carried on the left bow arm

**Rejected by the author, 2026-09-30:** wrist bent in the wrong direction and
elbow visibly impossible. These numerical checks failed to detect that defect;
do not use R2 as an approved or anatomically valid reference. R3 restores the
earlier hold for an unobstructed pose review.

Author direction: move the round shield off the horse's flank and onto his
left arm, hanging closer to the elbow with the hand visible. Preserve the
finger grip, other gear, horse, materials and idle timing from round 1.
The unchanged 56-cm shield could not fit this carry; the review candidate uses
the same design at 70% scale (39.2 cm), with the two enarmes at the upper board.
The whole bow-arm chain is held 16 cm outward / 12 cm forward and the bow is
upright, keeping the original hand-to-bow grip and finger local poses intact.

R1 source hashes are in `_work/loop_report.json`. R2 is isolated in
`_work/arm_shield_r2/`; the R1 renders remain available for comparison.
`arm_shield_r2.py` imports the R1 driver and replaces shield carry only in
that Blender process. R1 remains unchanged. The original face design and
materials are unchanged; the candidate changes scale and enarme placement.

Historical support is qualified: Ian Heath's *Armies of the Dark Ages
600–1066*, figures 13–14, describes a small shield on a mounted archer's
left forearm as probable use, not a universal regulation. Its 12-inch shield
is smaller than both the original 56-cm shield and this 39.2-cm candidate.
Source: https://warfare.ueuo.com/WRG/Dark_Ages-13-14-Tagmatic_Kataphraktoi-10C.htm

First inspect the idle fit from front, side, back and three-quarter before
rendering the loop. Bow shooting and all mounted actions need their own
clearance review; an idle-only pass cannot establish shooting compatibility.
Author review pending; not installed.

The fit search checks all 32 idle phases. It includes the actual masked mitten
hands from evaluated geometry, because the original arm mask changes vertex
indices; source group indices cannot be applied to that evaluated mesh. The
board is checked separately from straps against the bow hand. The straps are
selected by their leather material and exact two-loop vertex count, rather
than a broad position selector that could also move the shield board.
Arm calibration requires the elbow to stay outside the chest; wrist angle
alone previously preferred an inward elbow. Wrist straightness here is the
existing diagnostic, not a complete anatomical range check.

Rebuild `fit_arm_shield.py` first with the uniform-scale source through
`art/varangian/gear/run_blender.ps1`, then `arm_shield_r2.py -- proof` and
`-- loop`. `python compose_arm_shield.py` produces the review package under
`art/border_rider/review/arm_shield_r2/`. R2 records its extra helper and mount
hashes in both render reports. Current status: idle candidate only.

Final mount search: zero sampled triangle crossings across 32/32 idle phases
with bow, spear/strap, rider outside the attachment region, other hand, horse,
tack/reins, board against bow hand, and **board against the forearm sleeve**.
The separate board/sleeve test rejected an earlier fit that the broad
forearm-contact exclusion had missed. Only leather enarme/sleeve contact is
permitted; `audit_contacts_r2.py` distinguishes material contacts explicitly.
Current mount is 35% along the elbow-to-wrist segment, 26 cm down, face turned
30 degrees toward the rear from the character's left side. Longer straps bridge back
to the forearm, and both shield and straps follow the lowerarm bone rigidly.
No shield cloth/pendulum simulation is claimed in this round.

The shield is 39.2 cm in diameter. The bow arm has zero target shortfall;
the existing wrist diagnostic reaches 12.56 degrees across the actual idle
gesture. Full anatomical limits, eight rendered facings, live timing/layer
composition and all shooting poses remain untested.
