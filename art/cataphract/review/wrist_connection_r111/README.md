# Cataphract R111 — original wrist and fitted sleeve connection

Author correction: “The right hand/sleeve is not connected properly just like the
issue we had and fixed on the mameluke.” R110 remains the exact failed shown
baseline; see `INCIDENT.md` and `author_report.json`. Native 3D correction only.

The Mameluke R101 fit restores the original masked wrist and fits the existing
inner fabric and outer armor cuff around it. The Cataphract uses the same complete
original cuff geometry, topology, UVs, deform weights and rest bindings. Its hand
geometry/topology/UVs also match, and all 1,409 actual right wrist/hand vertices
match the native deform bindings. The unrelated Mameluke left-arm twist differs;
the bilateral comparison intentionally fails and is retained. No donor rig,
weights or left-hand data are transferred.

Only 80 original right wrist visibility entries and the matched 134 inner/190
outer cuff coordinates change. Every original fist coordinate, finger/joint pose,
UV, deform weight, material/texture, mount, horse/seat motion, cape/plume cache and
other model vertex remains protected. This is fitting existing geometry, with no
new glove or sleeve tube. Original sources and approved Mameluke fitting stay
untouched. `source_inventory.json`, `source_compatibility.json` and
`right_source_compatibility.json` distinguish the checks and their limits.

The failed original outer rim is up to 45.61 mm from the actual visible local
wrist at frame 0. The corrected saved gentle loop stays within 6.41 mm across all
289 integer/half phases, with zero checked cuff crossings through the original
hand/fingers. The rim-fit and fist-crossing checks are separate: zero intersections
alone can be obtained by leaving a gap. These finite local surface observations
do not certify general anatomy, continuous collision or author/game acceptance.

`scene_receipt.json` identifies the corrected gentle rest native;
`rare_scene_receipt.json` identifies the separate corrected rare horse idle.
Both preserve the original R110 full action and increased rider movement. The
saved-action checks compare every native rig pose, evaluated rider joint frame
and original weapon/shield mount with the actual source at every half phase.
Topology/UVs/deform weights, original hand coordinates, exact mask changes and
every untouched cuff vertex are checked separately from the geometry fitting.

## Review

`wrist_before_after.jpg` gives one close proof: failed source left, corrected fit
right. `wrist_comparison.jpg` and `arm_comparison.jpg` show front, actual right
side, quarter and unsaved unobstructed arm diagnostics. `wrist_before_after.mp4`
shows the complete 3.6-second loop with the same wrist camera. The three-angle
`rest_fitted_wrist.mp4` shows the entire mount and stronger original rider idle.
These are saved native production-material Cycles renders with the standard
Hoplite lights. Image composition adds only neutral backing, captions and layout.
The actual decoded phase inspection is recorded in `self_review.json`.

Quick proof A's side view was occluded by the shield. A is retained and excluded
as a side-fit proof; B uses the correct viewing direction. No model geometry was
changed to fix that camera. The checker first failed to import its local helper
under headless Blender; its exact script/log are retained and the corrected
checker explicitly includes the case directory. These failures do not change the
native fitting or waive a geometry gate.

## Reproduce without touching the desktop

From the repository root, use headless Blender 4.4 through `run.ps1`. Outputs and
logs refuse overwrite; use a restored clean case work area and unique tags.

1. `probe.py` records the exact Cataphract source and immutable approved Mameluke
   R101 fit, original coordinates, complete source poses and mask entries.
2. `compatibility.py` records the preserved full bilateral refusal;
   `compatibility_scoped.py` checks the actual right fitting scope and both full
   original cuff sources. Do not treat the bilateral refusal as a right-arm match.
3. `build.py` creates a separate native from the exact matching fitting patch.
4. `render_proof.py` produces matched native quick proof B; inspect it before
   spending time on complete action checks.
5. `check.py` reopens source/candidate and checks the complete equipped action and
   actual wrist fit. `render_loop.py` renders native matched wrist and full mount.
6. `build.py` and `check.py` with `-TaskArgs rare` apply/check the same fitting on
   the distinct rare horse action. They do not alter or merge its horse animation.
7. `py -3 compose.py` creates and decodes the actual review clips. Inspect every
   decoded phase and native proof view, then seal and back up the owned evidence.

`_work/reference_patch.json` preserves the exact fitting values; the receipts
record the original donor file hash and source mapping. Transfer a patch only when
the actual source geometry, topology, UV and relevant native bind match. Different
poses/actions still need their own wrist-fit checks. Do not replace them with a
whole-mesh preservation test or a no-crossing assertion.

Status: **PROPOSED author review; wrist incident remains OPEN**. Other actions,
lamellar/loadouts/shield variants, sprite export/routing and game acceptance are
separate. No game files, dependencies, desktop applications or other chats' work
were changed. The exact final native scenes and owned evidence are in the verified
private backup named by `backup_manifest.json`; Downloads is not used for scratch.

Author verdict 2026-10-13: **3D-APPROVED shown original wrist/cuff fitting**, “Good, now let's continue with tracked process.” Exact candidate and shown media are in `author_approval.json`. Propagation, other loadouts/actions, sprites and game acceptance remain separate.
