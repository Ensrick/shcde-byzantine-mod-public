# Mameluke R66 — medium mounted lance thrust

Current scope: a separate complete lance attack with windup, delivery and
recovery. No game launch, export or installation. Native author review pending.
Preserve the independently approved R63b upswing and provisional R65 descending
saber cut; neither source is overwritten by this round.

## Source and allowed transfer

The sealed author-approved Cataphract R66 medium lance action is the donor:
`art/cataphract/review/border_lance_r66/author_approval.json` in the Byzantine
repository. It derives from approved Border Rider R127 and ultimately
Quaternius UAL1 `Punch_Cross` (CC0). This is an adapted local mounted action,
not mounted motion capture or proof of historically correct technique.

`inventory.py` verifies the actual approved donor scene hash, opens it read-only
and captures its complete 2.5-second motion at 201 integer/half-frame samples.
It independently opens untouched Mameluke R42. Seventy shared rest bones and
the native arm guard setup match; all transferred starting body/control bases
also match the original Cataphract appearance inventory. There is no new
single-joint solver or finger authoring.

`melee.py` loads only the audited R63 assembly prefix, excluding its old saber
drawing and render/save execution. The native Mameluke retains his original
R19 left shield arm, fist shapes, skin weights, rest bones, materials and gear.
Current R60 bow-case fit and R56 live saddle coverage are restored using the
same approved assembly procedure. The saber stays in its native sheath.

The original lance palm and donor palm coordinates differ by less than one
micrometre in hand-local space. Its original shaft orientation remains fixed.
The lance grip station becomes 41.67% from the butt (1.333 m on the unchanged
3.2 m lance), matching the donor's accepted proportion. This is an attachment
translation along the intact lance; it does not move or deform the fist.
Pennon/tassel alternatives and other armor/horse/shield combinations remain
separate coverage, even if their appearance was approved previously.

## Verification and review

The actual final results belong in `checks.json`, `bake_receipt.json` and
`media_receipt.json`. No file's existence or this plan implies a passing result.
The tests cover fixed grip, unchanged original fingers/left controls, native
bounds, actual torso enclosure, donor basis equality and selected evaluated
lance/body/equipment surface crossings. Discrete checks do not certify every
contact, continuous clearance or universal human joint limits.

Use `art/varangian/gear/run_blender.ps1` in the shared repository, one owned
headless process at a time. Run `inventory.py`, then `melee.py` with
`action=overhand,mode=probe` or `mode=review`. The legacy `action` argument
only chooses the assembly loader; the new output is a medium lance thrust.
`compose.py` creates the multi-angle GIFs from unchanged Cycles PNGs.
`bake.py` writes a separate playable scene and verifies actual save/reopen.

Review complete decoded timelines and close grip/shoulder images before showing
the result. Native author approval, export, deployment and game acceptance are
separate stages. Do not infer the carrier's strike timing from this single thrust.

## Completed native candidate

201 procedural integer/half-frame samples pass the listed tests across ten
selected evaluated surfaces, with original fists/left controls preserved.
Maximum grip error:0.000127 mm; transferred source basis error below3e-7.
All201 keyed samples match after actual save/reopen, and201 saved-scene
integer/half-frame geometry samples pass the same gates. Other source saber
scenes remain byte-identical.

Four views contain200 native PNGs, all inspected in timestamped sheets. Side,
quarter and close GIFs each decode to50 frames/2500 ms. Review media, playable
scene and verified backup are local; author verdict, sprite export and game
acceptance remain pending. `visual_review.json` describes the self-review
coverage without claiming real-time playback or an independent reviewer.
