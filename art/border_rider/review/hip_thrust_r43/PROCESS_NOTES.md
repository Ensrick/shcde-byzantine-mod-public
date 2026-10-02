# R43 process correction

R41 conflated attack height with palm facing. R42 corrected palm facing but
retained a raised grip. Both were rejected. Resolve these as separate controls:
**grip location relative to the pelvis/belt**, **arm draw-back**, and **palm/haft
orientation**. Do not raise the hand just to lower an optimizer's wrist score.

The hip trajectory was inspected in true weapon-side and three-quarter keys
before a full loop. The palm center remains the original hand-local center;
the original digit matrices and source geometry remain unchanged. R43 tilts
the rigid shaft line inside that cup and solves the whole shoulder-to-wrist
chain. Axis-to-wrist distance is checked independently of palm coincidence.

Probes of the unchanged R42 socket at hip height produced either an inward
elbow or excessive wrist swing. A -45-degree socket tilt was worse; +45 degrees
improved ready/wind-up. A moving elbow-pole/contact-position sweep did not give
a convincing lower-wrist extension while keeping the elbow outward and the
hip-height grip; that sweep was not integrated. The final fixed fitting avoids
pole-branch jumps. Its largest legacy wrist-swing measure is in extension and
is explicitly recorded for visual review, not presented as anatomical approval.

Keep upper-arm-height bounds phase-specific: the preparation stays low, while
extension can move the upper arm forward. Keep the palm height bound through
the entire action. Numerical bounds are scoped regression guards. The author
still decides whether the complete motion reads as a natural hip thrust.
