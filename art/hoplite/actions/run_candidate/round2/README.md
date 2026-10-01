# Run round 2: lower carry and slower cadence

Author conditionally accepted the round 1 Sprint_Loop gait on 2026-09-30,
requesting slower playback, a lower right arm and a lower spear angle.
The exact checkpoint and protected fields are in `edit_contract.json`.

Right-hand target is 15 cm below round 1, with the shaft 40 degrees forward
from vertical (previously 15 degrees). Cycle is retimed to 27 frames at 30 fps:
900 ms, about 26% slower than the original 667 ms cycle. Phase and halfway
pose IDs remain 0–15. All saved body channels except right upper arm,
forearm and hand rotations match round 1 exactly; original fingers match too.
The source includes the retimed continuous action; GIFs use the same 900 ms.

32 sample poses: wrist diagnostic max 7.53 degrees, knuckle row 0 degrees,
planted drift 0 mm, minimum sole clearance 0.8 mm, pelvis range 53.898 mm;
no tested spear/body or shield/leg/boot crossings. Spear butt clearance is
148.8–200.5 mm. These are scoped mesh and grip checks, not proof of continuous
collision freedom or complete anatomical joint compliance.

**Approved**, author "that'll do", 2026-09-30, on `review/run_round2_2026-09-30/`
(source/package `4e8cd0f`). No atlas build,
installation or live travel test. Original round 1 remains immutable.
Render: `review/tools/run_run_review.ps1 -Out art/hoplite/actions/_work/run_review_r2 -Source run_candidate/round2/run.json`.
Package: `review/tools/package_run.py --frames art/hoplite/actions/_work/run_review_r2 --out art/hoplite/review/run_round2_2026-09-30 --source run_candidate/round2/run.json --cycle-ms 900`.
