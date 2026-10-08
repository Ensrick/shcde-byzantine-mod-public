# R62: diagonal across the back, underneath the shield

R61 is **rejected** by the author: its lance was nearly upright. Preserve that
scene, source commit 5ddbc0d2, media and receipts as failed native review history.
R60 bow-case fit and R58 full-body shooting motion remain approved.

Use actual shield axes: X across, Z up, -Y outward. R62 places the original
3.2 m lance at 45 degrees across this plane, through the shield center, with
the shaft 9 mm beneath the inward surface. Only its rigid attachment changes;
body, hands, shield, weapon mesh/material, horse/barding and approved case stay
unchanged. Carry on spine_03 each frame; show for lance loadouts, hide for sabre.
No Border Rider changes, extra physics, sprites, runtime or installation.
This review uses the existing ruddy/gold representative appearance. It does not
certify or export every armor/horse finish variant.

`preview.py` tests the actual saved R61 mount against a new diagonal guard (RED),
then fits R62 and repeats it (GREEN); unrelated transforms remain unchanged.
Its native back/side/front proof is available immediately, before full-motion work.
`review.py` adapts the exact R61 motion recipe through asserted unique markers.
Each sampled pose requires 35–55 degrees from shield up and a shaft lying in
the actual shield plane. It retains the complete standing/riding action and
loadout/mount checks, adds actual horse/barding surface contact observations,
and records all contacts instead of forcing a floating collision-free mount.
Minor clipping is allowed by the author; numerical passes are not acceptance.

The inherited inverse-matrix coefficient guard stopped on tiny native TRS
projection error. Exact production replay and actual-object storage probes are
recorded in `precision_diagnostic.json` and `rotation_storage_probe.json`.
`attachment_guard.py` now measures every mesh vertex in world meters (0.05 mm
maximum), separately from the diagonal/plane checks. Injected 1 mm translation
and 1-degree rotation must both fail. See `FAILURE_REVIEW.md`; the failed adapter,
input hashes and logs are preserved, not overwritten or marked successful.

Run the headless shared wrapper with `review.py` to reconstruct and drive the
accepted full-pose source; then run `compose.py` and `package.py` with bundled
Python. The saved blend is a live **representative pose**, not a baked 16-action
timeline. Reproduce full shooting actions with the recipe and recorded source
dependencies; do not claim the saved pose alone is a complete animation bank.

Outputs: `D:/CodexArt/shcde-mameluke-design/design_r62/`.
Native review ready: 208 finite attachment/loadout samples, 160 native frames,
complete four-second forward standing/riding loops in side/back views. All eight
relative shooting aims sampled numerically; these are not 16 new visual loops.
All 91 frozen source hashes and the original lance mesh remain unchanged.
Diagonal angle range: 44.9999705–45.0000115 degrees. Maximum world vertex fitting
error: 0.0184292 mm, below the stated 0.05 mm bound. Both injected drifts rejected.
Codex inspected all 40 phases of each rendered loop via eight contact sheets,
plus the native multi-angle and loadout proof. Author verdict remains pending.

Contacts are observations, not a clearance certificate: shield 208/208 samples
(max 102 triangle pairs), lamellar 184 (34), horse 15 (122), saddle underlap 8
(258), riding rear armor 4 (676), standing rear armor 4 (274). Minor clipping is
allowed, but counts alone do not establish its visible severity. Other-aim contact
severity and continuous clearance are not visually certified by the two loops.
No source-motion edits or outward floating offsets were used to hide contacts.
