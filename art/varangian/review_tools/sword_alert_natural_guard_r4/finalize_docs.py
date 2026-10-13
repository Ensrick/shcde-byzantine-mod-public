"""Summarize actual complete inspection without granting author approval."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';m=json.loads((O/'manifest_c.json').read_text());v=json.loads((H/'VISUAL_REVIEW_C.json').read_text());ph=json.loads((H/'PHASE_VISUAL_C.json').read_text());assert not m['failures'] and v['unique_native_frames_inspected']==270 and len(v['opened_banks'])==24 and len(ph['opened'])==16
(H/'README.md').write_text('''# Varangian natural upright sword guard R4 C

PROPOSED complete preview; corrected natural elbow/grip appearance and motion
await the author. Eight other action approvals retain their scope. No sprite
export, install, runtime or game/desktop interaction.

R3 B was rejected: "Nope, still bad, and still not a natural way to use the elbow
or hold a sword." It passed mechanical guard tests but placed the upper arm
strongly outward/forward and the blade across the face. Its194 receipt files,
scene, helpers and media remain frozen. Numeric clearance was insufficient;
the previous visual self-review did not catch the author's concern.

C uses the original G whole-body quiet loop and original E normal-arm calibration.
Its upper arm lies about30 degrees from hanging down, elbow below the hand and
blade steeply upright beside the right shoulder. An independent forearm control
turns around the measured elbow-to-wrist axis. This removes the need to raise
and turn the shoulder excessively to aim the sword. Original local wrists,
fingers, normal fist skin and the rigid palm-relative sword grip remain intact.

The actual equipped reference is [Motion Actor Inc / Hiroaki Tanaka](https://www.youtube.com/watch?v=zK5K4fVVnYw),
whose front guard at0:00 was inspected in the browser. It informs the relationship
of shoulder, elbow, hand and blade. It is theatrical and uncalibrated; no clinical
angles, historical Byzantine technique or imported reference motion are claimed.
The complete body timing remains G's original source, not this film's motion.
SOURCE_REFERENCE.json records inspected times and limits.

Six nondeforming native control/output bones, three wire control rings and keyed
curves drive the right arm. Shoulder combined swing80 degrees and axial twist40
degrees, mechanical elbow5..125 and alert45..100 degree bounds are unchanged.
New forearm roll is limited80 degrees each way; off-axis rotation, translation
and stretch are blocked. Driver/constraint signatures are checked before writes.
The equipped style gate also requires a lower upper arm, elbow below shoulder,
right-side hand/blade and75..90 degree blade elevation. These are action-specific
production/style bounds; they do not certify universal human joint anatomy.

The lowered guard exposed overlapping right underarm mail/chest panels. Failed
sleeve-only, finite-difference precision and incomplete primitive selections are
preserved. B's saved contact check then rejected16 forearm/chest pairs: six
clavicle-only chest triangles had been wrongly included in the sleeve patch.
C corrects that support classification without changing arm pose/limits or the
saved forearm gate. One local corrective fits366 garment vertices; sleeve movement
is bounded52mm outward and body underarm45mm inward. Topology, weights, UVs,
materials and all original garment keys remain unchanged. Elbow surface checks
now include clavicle-only chest triangles instead of omitting that margin.
All failed scenes/helpers/logs and exact local archives remain available.
The interrupted phase worker's12 exact PNGs were pinned before resuming the four
missing views; its stale worker record and the resume header failure are retained.

Twenty-three actual saved-rig tests pass, including real rejected R2/R3 RED,
current C GREEN, invalid requests without partial writes, native swing/twist and
elbow bypass, disabled/widened/changed guards, stretch and forearm-roll endpoint,
off-axis and invalid-input checks. Complete181 saved half-frame poses pass source
timeline/hand/grip/gear preservation, arm controls, equipped named surface contacts,
planted soles and loop seam. Both pure fists retain1018 left/993 right vertices.
An additional opening-pose audit compares actual left arm world matrices and
evaluated left skin/armor to G: errors below0.4micrometers. This is a frame0 audit,
not extra full-loop coverage. Source near-coincident sleeve layers can change
raw triangle counts under floating-point differences; all raw counts remain in
the manifest and nonlayered contacts keep their original rejection gate.

All270 unique game/quarter/side native frames were opened across24 chronological
banks, including closure against the opening pose. Sixteen matched phase/baseline
and diagnostic images were also opened. Actual observations and limitations are
recorded in PHASE_VISUAL_C.json and VISUAL_REVIEW_C.json; numeric results and this
self-review cannot establish author approval. No independent reviewer is claimed.

The three-second native loop repeats twice at exact30fps in compact MP4s:

- [Game angle](../../review/sword_alert_natural_guard_r4/alert_game_c.mp4)
- [Quarter angle](../../review/sword_alert_natural_guard_r4/alert_quarter_c.mp4)
- [Side angle](../../review/sword_alert_natural_guard_r4/alert_side_c.mp4)
- [Unobstructed right elbow](../../review/sword_alert_natural_guard_r4/proof_e/diagnostic_arms_true_side.png)
- [Rear cloak](../../review/sword_alert_natural_guard_r4/proof_e/alert_rear_045.png)

The original left arm remains frozen/source-checked; it has not received these
new right-arm controls. The cloak is inherited fitted kinematic motion, without
a new Cloth solve. Sampled triangle crossings do not prove containment, penetration
depth or continuous collision avoidance. Source cuff/sleeve/grasp layering remains
disclosed. Material node/default/link and packed-image protection is covered; no
universal shader-property serializer is claimed. Native banks were inspected;
real-time video playback was not inspected. REVIEW_RECEIPT.json pins the exact
candidate, helpers, inputs, opened banks/phases, tests, videos and prior approvals.
''')
(H/'INCIDENT.md').write_text('''# R4 natural guard incident — corrected preview proposed

Author rejected R3 B: "Nope, still bad, and still not a natural way to use the elbow
or hold a sword." Original R3 scene and194 receipt files are preserved. Source
preview only; no installed game version/log is involved in this correction.

Reproduced control limitation: lowering the coupled arm without independent
forearm axial rotation leaves blade13..32 degrees. Shoulder-only aiming created
an excessive outward/forward upper arm despite valid mechanical hinge/cone
bounds. Previous numerical and visual review did not establish an ergonomic
equipped guard. C adds a measured-axis bounded forearm control while preserving
original wrists/fingers/grip and native source body/left-arm channels.

Native guard regression uses actual saved R2/R3 failures and candidate mutations;
23 tests pass. The source scene, hierarchy/bind, local hands/fists, props,
materials/UV/weights/old garment keys and source motion remain protected at181
saved half-frame poses. All named nonlayered contacts, floor and loop gates pass.

Wardrobe failures were preserved before each repair. The saved B checker rejected
16 BG forearm crossings through six chest triangles. Exact primitive audit found
clavicle-only chest weights were incorrectly selected as sleeve. C separates
deform-arm sleeve from chest support with the same52/45mm fitting caps. Native
forearm contact rejection remains unchanged; mixed elbow/chest partition is
stricter and includes that clavicle margin. One366-vertex armpit corrective;
original model payload retained. Helper input-path failure also preserved.

Complete270 native frames in24 three-view banks and16 phase/diagnostic images
actually self-inspected. All native/media/inspection hashes are pinned; no stale
B frames are presented as C. Compact MP4s show two exact30fps native cycles.
Prior R3/R2/G receipts and scoped approved native/media hashes reverified.

Self-audit against ENGINEERING_REVIEW/FAILED_CHANGE_REVIEW: failed evidence and
earliest source/control/wardrobe causes reproduced, bounded native RED/GREEN
checks and actual saved/rendered paths covered. Author quality verdict remains
pending; no independent review, continuous/containment collision or clinical
certificate is claimed. Kinematic cloak/source left-arm limits remain. No sprites,
export/install/runtime/game/desktop interaction; unit acceptance stays open.
''')
(H/'CONTRACT.md').write_text('''# R4 acceptance matrix

| Requirement | Evidence | Status |
|---|---|---|
| Natural upright equipped sword guard | Actual equipped human reference, native lower upper arm/down elbow, independent forearm roll, full motion/close-ups | C proposed; author verdict pending |
| Enforced arm controls | Native cone/twist/hinge/roll/fixed transforms with invalid/bypass/disabled/widened tests |23 actual saved-rig tests pass |
| Normal hands/grasp and source approvals | Original local wrists/fingers,1018/993 pure fists, palm mount, complete other timeline and recorded asset payloads |181 saved samples pass; scoped approvals and prior receipts unchanged |
| Garment/contact/floor/loop | One bounded armpit corrective after frozen failures; native named evaluated contact and sole/seam tests |181 samples pass; no continuous/containment certification |
| Complete action, no stale media |270 native frames/24 banks,16 phase images, exact candidate/input/opened hashes and three30fps MP4s | Actual self-inspection complete |
| Honest review/deployment | Local biomechanical/source/cloth limits disclosed; author's corrected guard verdict required | Author pending; no sprites/install/runtime/game/desktop |
''')
(O/'changes.md').write_text('Lower upper arm/down elbow and upright sword beside shoulder via new measured-axis guarded forearm roll.\nOriginal local wrists/digits/normal fists/grip and complete other source body/left-arm/gear retained.\nOne bounded52/45mm right armpit garment key,366 vertices, original topology/weights/UV/materials/old keys retained.\n23 saved-rig tests and181 sampled native preservation/contact/floor/loop checks pass;270 native frames/24 banks plus16 phases self-inspected.\nAuthor quality pending,8/9 other action approvals retained; inherited kinematic cloth and sampled-surface/clinical limits disclosed.\nNo sprites/export/install/runtime/game/desktop.\n')
print('COMPLETE_C_SCOPE_DOCUMENTED')
