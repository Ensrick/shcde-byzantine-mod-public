# R31 proposed waist correction

The belt and waist padding in R30 used the same bone-weight blend at every
vertex, so the band moved as one rigid shape. The upper skirt had a different
attachment, while the front plates followed the thigh too strongly during the
step. Fixing the upper attachment alone left that front kick unchanged.

R31 uses the original Quaternius clothing belt's varying weights as a spatial
guide for the belt, padding, lower chest and skirt mount. The front plates and
their trim receive 15% additional waist support, keeping at least 85% of their
original thigh influence. Lower rear and side weights stay exact. All changes
are to skin weights; the original armor shape, size, material, rig, hands and
carry action are preserved.

The complete saved walk passed preservation checks at 241 half-frame phases.
Independent replay reduced the strongest front plate excursion from 223.7 to
190.3 mm and the padding/skirt attachment mismatch from 22.1 to 2.0 mm RMS.
All 180 native rendered frames in three views were inspected. A stronger 35%
support trial introduced a knee penetration and was rejected despite better
flare numbers. These measurements support this specific carry walk, not a
general all-action clearance claim.

State: **PROPOSED**, pending the author's visual fit verdict. The existing cape
replays are held hidden during fitting; a new equipped bake follows accepted
fit. Source rear panel irregularities and the narrow rear shoulder strip remain
visible in the control and candidate. No sprite render or installation occurred.

See `PROPOSED_REVIEW.json`, `VISUAL_REVIEW.json` and `FAILURE_REVIEW.md` for the
exact native, evidence, scope and failure-prevention checks. The preview folder
and readback-verified native backup are in Downloads.
