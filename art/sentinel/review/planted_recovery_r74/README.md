# Sentinel R74 — calm idle and planted shooting recovery

R73 source preview rejected by the author on 2026-10-07: “idle animation
looks sped up like crazy so he's hyperventilating”; “he doesn't step back
in naturally, he sweeps his legs”. R73 was never installed. Previous source
approvals and the failed R73 pixels/poses remain preserved. U-SEN-10 stays open.

Reproduction: R73 preview assigned 100 ms to each of sixteen samples from an
eight-second source, compressing playback fivefold. Its recovery interpolated
both world-foot contacts toward idle while lowering their original lift, and
did not gate horizontal movement on an airborne swing. Endpoint and arm/body
checks passed but did not test foot-ground translation or display cadence.

R74 preserves the shot's retrieval, profile draw, fingers, bow geometry and
native projectile beat. After release, the left foot supports the body while
the right foot lifts, returns on a single short path and lands; the small left
adjustment follows that landing. The pelvis shifts with the returning support.
This is a scoped procedural correction, not a transferred bow donor. Original
Quaternius Walk_Loop is inspected only as a contact/lift reference; it does not
provide the archery action. Source provenance: local UAL1 CC0, hash
69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997.

Idle previews sample the unchanged current R38/R39 eight-second source at
64 phases and display each for 125 ms. Future native routing must use an
independent cosmetic idle clock at this duration, rather than squeezing the
whole source into the Archer's short sixteen-phase ping-pong. This is not
implemented/live-tested by a preview render alone.

External outputs: D:/CodexArtReviews/sentinel_planted_recovery_r74.
Current runtime observed at investigation: 0.1.54, original R70 Sentinel
atlas. No deployment or game interaction. Full source verdict, other shot
heights/alert entry, complete export and exact-version live acceptance remain
open. Self-audit by Sol; no independent review claimed.

`verify.py` checks the preserved rejected R73 data first: fivefold idle
compression, insufficient return lift and left-foot movement before the right
foot lands. Its candidate guard uses measured ankle lift/support order and
actual weighted boot soles at all24 post-release samples, plus all69 equipped
arm/body samples. These are local action guards, not universal anatomical or
naturalness thresholds. Original upper-body/finger local controls are compared
with the protected R73 complete release; the pose tolerance is unchanged.

The first disposable audit wrapper failed before setup because it tried to
replace a marker inside another wrapper. The retry expands the R74 recipe
before injecting the read-only audit. The failure log is preserved externally;
it was not counted as a passed sample. No protected source file was edited.

The first foot-order guard included the first sampled pose after landing in
its “before landing” interval, falsely counting4.38mm of the following small
left step. The interval is now strictly before the detected landing sample;
the3mm guard is unchanged. Independently, every actual boot sample has at least
one sole at ground level, and the recipe starts the left step only after the
right swing parameter reaches its endpoint. Keep these sampled guarantees
separate from a continuous physics/balance claim.
