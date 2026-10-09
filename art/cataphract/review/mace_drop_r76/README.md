# R76: mace death and drop

Separate proposed equipment adaptation of the exact approved R72 shared fall. The original rider/horse motion, both common shield fits, cloth, horse arrow and rider blood are protected. Only the original mace attachment/released world track and lance/mace visibility change. No finger poses, anatomy limits, meshes, materials or body animation are authored here.

## Native attachment and physics

The existing mace palm socket provides the original hold through frame14. Release occurs on frame15, matching the accepted lance fall. `simulate.py` uses the initial native deform-stage collision bake and computes the original closed mesh volume centroid, offsets an isolated native Bullet convex-hull proxy to that center, and preserves the actual render mesh. The proxy uses1.2kg, low rebound,40 substeps and100 solver iterations, frozen animated body/horse/equipment/shield collision surfaces and a ground plane. The400-frame raw simulation remains in ignored `_work` for convergence checks. A static corpse hold begins at the first settled frame within153..193 only if80 further raw frames satisfy the unchanged drift threshold; a still-moving drop must fail rather than be arbitrarily frozen. The selected cache settles at153.

## Preservation and review

`check.py` reopens exact source and candidate and checks385 integer/half phases. Every original nonmace evaluated mesh (including all shield variants, cloth, blood, arrow and hidden lance) and all local/world rig poses must remain exact. All original base meshes/UVs/weights/material values survive save/reopen; native control constraints remain intact. The original mace grip is compared through14. Actual mace surface crossings are checked against the body and all16 shields; handle/palm occupancy while held is an intentional grip contact. During exit, shaft-only contact is separately recorded through frame17 and within localZ0.06..0.20m around the original0.115m station; head/body contact remains a failure. Floor tolerance2mm. An upright-rest chest-envelope style classifier is not used to certify a fallen body; no new posture is authored.

Complete ordinary/round and horse-arrow/kite fixed-view clips, a complete side view and additional opposite contact phases are rendered before author review. Native production lights/materials are retained; only review cameras/ground, visibility, captions and encoding change. `ENTRY_INCIDENT.md` preserves entry and unused-data persistence failures. Numeric results and an author's 3D verdict remain separate from sprite export or game acceptance.

## Reproduction

Run `reproduce.ps1` from the repository root. It executes one hidden headless Blender job at a time, then ordinary Python composition/decode. Blender4.4, the hash-matched R72 receipt/scene and existing gear/render helpers are required. Preserve all approved frozen scenes. Local caches live in ignored `_work`; do not erase another chat's scratch data.

Status: 3D-APPROVED shown ordinary/arrow mace deaths, 2026-10-09. Complete native multi-angle media self-reviewed; author: "Great! Next?". Other loadouts/export/game remain open. Not exported or installed.

The initially captured400-frame native cache is preserved in `inputs/native_drop.npz` with its original simulation receipt/hash. Default reproduction uses that exact cache; `-FreshPhysics` explicitly creates a new unapproved bake which must pass the complete gates. Independent Bullet runs are not claimed to be numerically identical. Failed FINAL/clearance-shell probes are not selected.

`fit_drop.py` corrects only the measured rear-armor contact interval of that cleaner native cache: a10mm peak world translation over frames36.25..48.25, cosine-squared with zero value/slope at both endpoints. Rotation, scale and settled physics remain unchanged. The49-quarter-phase rear audit is clear. This is an explicit fitted display track, not a claim of raw Bullet-only clearance. Complete saved all-body/all16-shield and visual checks remain separate.

## Completed saved checks

385 actual integer/half phases preserve every original nonmace evaluated mesh and all local/world rig poses. Original base meshes/UVs/weights/materials unchanged; native controls pass. Original held source half-phase world matrices agree within4.76837158203125e-07. No forbidden body/all16-shield crossings. Intentional closed-hand handle exit contacts14.5..16.5 are separately bounded/reported; no finger changes. Floor minimum0.0018454755105983267m; real settling plus80 further raw frames checked, hold from153. See `saved_checks.json`; finite tests are not author/game acceptance.

## Complete visual review

All three97-frame movies were decoded and inspected in12 complete sheets: round ordinary death, kite arrow death and kite side view. Both opposite contact sequences (14frames total) and three native640px landing close-ups were also inspected. The mace is dark and partly hidden at whole-action scale; unchanged-scene close views confirm it lies beside the rider on the ground. Original fall, shared shield drop, arrow and late blood pool retained. See `self_review.json` and `landing_diagnostic.json`; this is a proposed3D review, not author approval or game acceptance.

Preview: `mace_deaths.gif`; full side movie: `kite_arrow_right.mp4`; additional phases: `contact_angles.jpg`. Diagnostic cameras can be reproduced separately with `diagnose_landing.py` after the saved checks/render stage.

## Author verdict, 2026-10-09

3D-APPROVED shown ordinary/arrow mace deaths: "Great! Next?". `author_approval.json` pins the exact candidate and shown media. Other action/loadout combinations and native sprite/game integration remain open.
