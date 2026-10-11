# R108 — further helmet tone lift

**PROPOSED; author review pending.** The author's R107 verdict was “Still a tad
dark.” Its exact native, renders, receipts and backup remain intact.

This separate candidate lifts the existing textured steel's dark and middle
tones with gamma 0.85 on final albedo. Both actual helmet materials use it. The
R107 steel ramp, original albedo/normal textures, mottle/wear, metallic and
roughness are retained; no emission or geometry change. Original armor/team
colors and the R106 motion, grip, shield, horse and cloth remain unchanged.

`scene_receipt.json` pins the source and candidate. `saved_checks.json` covers
saved/reopened geometry/UVs/weights/shapes, all original images/materials/actions,
attachments and 11 native pose samples. The normalized graph check permits only
one declared gamma node and replaced Base Color edge per private helmet clone.
It does not approve anatomy, contacts or the whole animation/unit.

The first save omitted the two unused former private shader references and was
refused by the unchanged preservation gate. `INCIDENT.md` records the diagnostic;
the corrected R108B retains those original graphs with fake-user reference flags.
The failed native/logs remain intact. This changes reference retention only.

Fixed-camera native before/after and lamellar/scale comparisons use the same
frame and sprite-path Cycles lights. Front/full/side/rear and native-density
proofs are recorded in `render_receipt.json` and manually reviewed separately.
Only labels/neutral presentation background are composited; no sprite repaint.
`self_review.json` retains pending author tone and game acceptance.
All 14 native views were self-reviewed through the close before/after, full,
side/rear and native-density pairs; no new motion review is claimed.

Reproduce using `prepare.py`, then headless `run.ps1` with `build.py` and
`render.py` in order, `compose.py`, actual image inspection, `seal_review.py`,
`backup.py` and the private-index `record_art_only.py`. Use fresh output folders
for repeats; never overwrite earlier sources/renders/logs. The owned work log
records this source correction while shared board statuses/foreign work remain
unchanged. No sprite export, runtime, installation, game launch or desktop use.
