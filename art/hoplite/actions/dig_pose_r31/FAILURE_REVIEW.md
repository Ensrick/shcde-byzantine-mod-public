# R31 incident: high working hold, excessive LH travel and forward lean

Author, 2026-10-07:

> I see part of the problem. His left arm is gripping way too high on the shovel. It really shouldn't be like he's sliding his left hand grip that much. He also has the shovel positioned too high so when he puts it straight into the ground he has to lean way too far forward

**PROPOSED STATIC PAIR — AUTHOR PENDING.** Review the lower start and
buried finish first; no intermediates, motion approval, full bank, lift/toss/
recovery, export or installation. B4 remains unchanged and U-HOP-02 stays open.

Preserve R30 source commit `888821978a12dd1e2a89c0564e61d41895b69573` and native B
SHA-256 `28935bec30b1607f41f6123978d8cdb57bbf8d2330c83871958c90456cddc578`.
Its 145 saved-scene samples passed their declared numerical scope. Selected
pixel review found no exterior sleeve break or grasp pop; it described a
controlled arm extension followed by a body press, easing almost to a stop at
contact. Those receipts remain valid evidence of their limited checks, not
acceptance of the author-rejected style.

Expected: a lower working hold with LH around the actual shaft midpoint, little
or no sliding across the stroke, and a buried finish without extra forward lean.
R30 instead retained the high p14 tool start (tip about 0.375 m), moved LH
34.61 cm and finished with 10 degrees additional working lean. Its preserved
contacts, joint bounds, burial and continuity checks did not enforce the new
hand-height/travel/start-height/style limits. Passing geometry was insufficient.

R31 now allows a separate revised start from p14's protected calibration:
coordinated body/shoulder/head/elbow pose, a lower rigid shovel and an LH axial
station around the measured shaft middle. The historical approved p14 file,
source approvals and old R30 records remain unchanged. RH complete contact and
station, both palm/radial orientations, all fingers, original assets/rests/
lengths/scales, arm/knee hard caps, source feet and back-shield mount are protected.

The pair should preferably keep LH travel at zero, with a 6 cm maximum measured
from the new start. Start tip Z must be at most 0.20 m, finish at most -0.06 m,
shaft pitch at most 48 degrees and additional lean at most 0 relative to p14.
These are style targets, not new physical caps. The selected start uses 12 cm
hip support and the finish 22 cm, with preloaded knees; do not promise a shallow drop
or infer hip/ankle-cone, balance or complete anatomy acceptance from reach alone.

Selected start is `out/start_probe.blend`, SHA-256
`c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f`.
Selected finish is `out/probe_finish_constant.blend`, SHA-256
`7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06`.
Both use LH offset 0.255 m, placing the measured grasp around 0.52327 m against
the wooden shaft's 0.525 m midpoint. Independent grasp measurement is 0.523274 m;
relative axial travel is only 0.268 micrometres of roundoff around zero.
Start pitch/yaw/roll are 47.010/15/0 degrees, tip (0.295505,-0.945319,0.18) m.
Finish values are 48/15/-10 degrees, tip (0.370269,-0.995684,-0.06) m.
Both add zero lean relative to p14. Fitter knee flexion L/R is 62.43/73.63 degrees
at start and 82.96/93.35 at finish: this is a lower preloaded stance, not proof of
arm-dominant movement. Finish RH flexion is about 35 degrees with a down-facing
pole. All four actual combined skin+sleeve/cuirass/shield pairs independently
have zero crossings in both poses; the protected source contacts/fingers/assets/
rests/lengths/feet/back-shield mount pass their saved-pose scope.

The initial 0.20 m-high start at original tool XY failed 48 bounded cases against
left-arm limits. Repositioning the tool produced the selected 0.18 m start.
The earlier finish with 4 cm LH travel remains in `out/probe_finish.*` but is not
selected. These are preserved fitting stages, not widened original anatomy caps.

`out/inspect_pair_independent.json` SHA-256 is
`34347f7732c84445fc8b36fc765eb649c539cbf40bc33a11f4d4e5c301d3db5b`;
`static_pair_checks_passed` is true with no failures. Actual torso angle is
28.908701 degrees in each pose, versus 37.050008 at the old R30/R29 finish.
The start left supination reserve is only 0.050382 degrees to its unchanged hard
upper bound. Future intermediate poses must preserve that guard; this static pass
does not establish an interpolated contact path or permit widening a limit.

The completed `../../review/dig_pose_r31/static_pixel_review.md` covers eight
actual right/front34/left/game views, with coherent palms/fingers/cuffs/outfit
and shield. The ready elbow sits farther forward, the pair is a deeper crouch,
and the finish is not visibly near-lockout. No exterior detachment was found,
but those silhouette/stance choices still require the author's verdict.
Portable reports are `saved_pair_checks.json`, `contact_workspace_audit.json`,
`start_fit_receipt.json` and `finish_fit_receipt.json`, pinned by `manifest.json`
under `../../review/dig_pose_r31/`. The initial case contract remains unchanged.

The original distal selector excludes proximal upper-arm/intentional joins;
hidden interfaces, complete anatomy, full-body collision freedom and balance are
not certified. All intermediates, timing, forcefulness, lift/toss/recovery,
full-bank/export/install and U-HOP-02 remain open. B4 remains unchanged.
