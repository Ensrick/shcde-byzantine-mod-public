# R74: mounted lance cheer

Separate **PROPOSED** lance variant of the author-approved complete R73 mace cheer. No game/export changes.

## Source and allowed change

`case.json` pins the exact accepted R73 frozen scene and R66 native lance mount. R73 used the inspected human-authored KayKit Knight Cheer (CC0) as its gesture reference; its donor audition, adaptation and license records remain in `../cheer_r73/`.

The original 3.3 m lance is attached to the original actual right palm socket at the approved 1.375 m station from its butt (41.67%). The mace is hidden. No finger edits, wrist refit, bone changes, shortened pole, mesh edits or new arm motion. Rider, horse, shield carry, materials, original native limits and already solved cape/plume samples are preserved. The whole native raise, small raised gestures and recovery last 4.5 seconds (180 frames at 40 fps, with duplicate endpoint).

## Reproduction and checks

Run headless jobs sequentially, through `art/varangian/gear/run_blender.ps1`: `build.py`, `check.py`, then `render.py`. Compose and decode review media with ordinary Python using `compose.py` and `audit_media.py`. The ignored `_work/` folder is on the repository drive because the protected D: scratch drive is full; do not clear another chat's files.

`probe.json` retains the initial 13-phase native lance clearance check. `check.py` reopens source and candidate: exact action curves, base geometry/weights/materials, complete cape/plume samples and 361 integer/half-frame actual poses. The pole is tested against every visible mesh surface, including the selected shield. Intended glove contact is compared by its original pole/glove triangle IDs, not demanded to be zero. The original rest-elbow-height style condition alone remains excluded for this raised-weapon cheer, as in R73; native rotation bounds are unchanged.

Rendering uses native production lighting and source materials, a taller camera frame for the full original lance, three complete movies and five-angle phase stills. Bitmap processing only composites alpha onto gray, labels frames and encodes/resizes reviews. It does not invent or repaint model details.

These finite samples do not certify continuous collision, other loadouts, sprites/carrier routing or gameplay. Author review of this lance action remains pending.

## Completed native preservation/clearance check

`reopen_check.json`: 361 integer/half samples, all 37 visible non-weapon/non-glove mesh surfaces checked against the pole, no reported intersection pairs. The intended 134 pole/glove triangle-pair IDs remain constant. Protected rider/horse/shield and cape/plume vertex difference is exactly zero; finger basis difference is zero. Original action curves, all mesh signatures/weights and material fingerprints match R73. Palm-station error is at most 0.000000253 m; exact start/end recovery. These are sampled checks, not author acceptance.

## Review outputs

`quarter.gif` / `quarter.mp4`, `right.gif` / `right.mp4` and `rear_quarter.gif` / `rear_quarter.mp4` show the full action and recovery. `angles.jpg` has five camera angles across eight labeled phases; `grip.jpg` has four native close-ups. All248 native renders are retained locally. All228 decoded movie frames (ten sheets), the gallery and four close-ups were inspected; see `self_review.json`. All three native start/end image comparisons are pixel-identical.

State: **PROPOSED**, complete self-review, author verdict pending. Mace cheer acceptance is recorded separately in R73. Other action/equipment combinations, carrier/sprite export, installed receipts and in-game acceptance remain open.

## Author verdict, 2026-10-09

Shown complete lance cheer **3D-APPROVED**: “Good enough, NEXT!” Exact candidate72ecc3f8 and scope are in `author_approval.json`. Earlier proposal/check receipts are historical; approved sources stay unchanged. Shield compatibility proceeds separately in R75. No game install.
