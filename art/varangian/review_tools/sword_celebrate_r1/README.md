# Varangian sword-and-shield celebration R1

PROPOSED; author review pending. The horizontal sword R7 was approved with
"Excellent! Next?" (proposal `d61722fe`, approval `bd873152`). The next
unapproved sword checklist action is Celebrate. Both accepted sword attacks
remain frozen and separate from this candidate. No sprite export or installation.

Current actor source: `review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend`,
SHA-256 `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520`.
Use its original native65-bone rig, current meshes/materials, actual armored
boots, original40 digit bases and fitted sword/shield/clasp mounts. The new action
is `Varangian_Sword_Celebration_R1`: raise, salute hold, return to the guard.

Reference: original CC0 Kay Lousberg Cheer,18 complete source samples viewed
from multiple directions, recorded in `case.json`. Its different proportions
and named rig require an adapter; the available KayKit pilot is not a completed
adult equipment transfer. Its actor is never appended into this preview. The
native B3 salute supplies a limited relative-motion adaptation on the current
guard, evaluated against that human-authored raise/hold/lower reference. This
earlier AI-authored motion is a checkpoint, not evidence of animation quality.
The equipped Varangian motion remains a new candidate needing author review.

The first relative-pose trial lifted its sole samples27.476mm. It was preserved
and stopped before full cloth/rendering. [Incident](INCIDENT.md) records the
actual RED stance regression, cause and narrow native-leg correction. The
corrected native body retains both original ankle footprints and foot rotations
with source bend planes and fixed segment lengths, refusing unreachable targets.
Saved actual sole drift is0.298mm against the unchanged4mm source-stance gate.
This is an action-specific observation, not clinical joint or continuous contact
validation. Native body loop returns within3.58e-07;361 quarter-frame poses and
91 actual integer boot surfaces are recorded. No equipment or finger re-fit.

The original relative arm path also crossed the helmet; the initial observation
report was mistakenly read as a pass before its failed assertions were inspected.
The whole right arm now turns outward smoothly through the salute, retaining
the original forearm/wrist/finger relationships and rigid sword mount. Complete
equipment assertions must pass before cloth and on the reopened final scene;
the runner has an explicit failed/complete state and `all_passed` is set only
after every assertion. The original RED scene/report remain preserved in the
incident. A posed still alone does not establish equipped clearance.

Fresh native cloth uses gravity, sewn neckline pins, native body/armor/head,
sword and shield colliders and self collision. The125-frame solver samples are
frozen without smoothing, output projection or wind. Preview25–125 includes
the complete3-second body action plus a short recovery settle, at native30fps.
Production Cycles lighting/materials,320square,6samples, CPU/two threads;
quarter, side and game cameras. All native integer frames are rendered.

Serial reproduction: headless Blender4.4 with two threads, BelowNormal,
`--python-exit-code 1`: build.py, pipeline.py, asset_checks.py; bundled Python
package.py; Blender encode_video.py; bundled Python check_video.py and
freeze_receipts.py. `plant_regression.py --baseline` intentionally fails the
retained saved trial. Source scene never changes. Helpers stay in review_tools;
generated scenes/media live in the matching review round on the artifact disk.

Coverage: original protected mesh positions, original finger bases and rigid
mounts; saved native body loop/segment lengths, actual nonempty sole samples;
sampled sword/shield/head/helmet and actual weighted lower-body triangle
surfaces. Surface checks do not establish containment or continuous collision.
Cloth and all arm/garment fitting still require complete visual review. Semantic
asset comparison separately checks original geometry/UVs/weights/materials,
images, hierarchy and native rig while allowing the two new cloth layers. Actual
video containers verify native sample counts and30fps; no interpolated frames.
Reviewer: Sol (ChatGPT Codex), self-audit, not independent review.

## Final saved-scene and media evidence

Final fresh-cloth scene SHA-256 `495ba55518b27c70ba01a67e6a66cb220a1d433e654b875820772a4caf2079bb`;
body SHA-256 `9eed000c414771152c54e2860e7b9cef9ea34b701ba200805c2c3e84a433750a`. Reopened361 quarter-frame
body observations preserve the guard within3.58e-07, segment lengths within
3.72micrometers, and actual sole samples within0.298mm. Reopened201 half-frame
poses retain53 protected mesh position hashes,40 original finger bases within
1.50e-06 and rigid mounts within2.81e-06. All101 integer equipped surface
samples clear sword/shield, either prop/head/helmet and sword/actual weighted
lower body. Other sword/body contacts stay in the original right-wrist grip
region (maximum120.83mm from the wrist). Largest half-frame bone step is
2.870degrees; full reviewed image banks include that movement neighborhood.

Semantic comparison returns zero differences for69 original meshes,53materials,
65 native rest bones/modes, original hierarchy and packed images. Both external
petal textures additionally have matching real file-byte and nonempty decoded
pixel hashes. The first broader audit stopped on its unhandled external-image
coverage and a reversed helper return tuple; those are corrected locally with
explicit image coverage and type checks, preserving the incomplete report.
The source/candidate files remained byte-exact throughout read-only comparison.

All303 native rendered images were inspected in15 readable banks,101 each in
quarter/side/game views, including entry, raise, hold, recovery and settling.
`self_review.json` records observed scope and limits. All three MP4s contain
101 native samples at constant30fps,3.366667seconds, checked from their actual
container timing tables. Native GIF centisecond timing lasts3.43seconds.
No interpolated media or real-time-playback claim. Author complete-motion verdict
is still pending; this source-only incident and the remaining unit set stay open.
