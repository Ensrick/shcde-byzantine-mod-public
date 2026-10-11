"""Write completed scope only after actual full native-bank self-review."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
O = R / 'art/varangian/review/sword_alert_arm_guard_r3'
v = json.loads((H / 'VISUAL_REVIEW_B.json').read_text())
m = json.loads((O / 'manifest_b.json').read_text())
assert v['state'] == 'COMPLETE_NATIVE_BANK_SELF_REVIEW'
assert v['unique_native_frames_inspected'] == 270 and len(v['opened_banks']) == 24
assert not m['failures'] and m['sampled_poses'] == 181
assert v['candidate_sha256'] == m['candidate_sha256']
def span(key):
    vals = [q['controls'][key] for q in m['rows']]
    return f'{min(vals):.3f}–{max(vals):.3f}'
elbow = span('elbow_outward_m')
flex = span('flex_deg')
blade = [q['sword_elevation_deg'] for q in m['rows']]
elevation = f'{min(blade):.3f}–{max(blade):.3f}'
(H / 'README.md').write_text(f'''# Guarded sword/shield point-up alert R3

PROPOSED B; corrected elbow and stance author review pending. Other eight
complete-action approvals retain their original scope. No sprite export,
installation, runtime or game/desktop changes.

The author rejected R2 A for its warped/tucked elbow and asked for actual joint
limits and control curves. The saved rig had zero arm/wrist constraints, no arm
control shapes and no enabled IK limits. The old builder directly rotated the
deform upper arm. Its bend/fist/forearm checks omitted mixed elbow skin, shoulder
swing/twist and outward elbow position. Its numerical pass was insufficient;
visual self-review also missed the defect. The elbow was 12 mm inward of the
shoulder and bent about 115 degrees. R2's scene, media, logs and 106 receipt
entries remain frozen, alongside rejected G and its 214 prior receipt entries.

B adds five nondeforming sword-arm controls/output bones. Native expression
drivers cap combined shoulder swing on an 80-degree cone and axial turn at
40 degrees. A calibrated native elbow hinge blocks sideways rotation and caps
mechanical flex at 5–125 degrees. Fixed inherited joint offsets and unit scales
prevent new translation/stretch. Visible wire controls and keyed property/hinge
curves are in the saved scene; no external Python driver handler is required.
The pre-key alert gate further requires 45–100-degree flex, an outward elbow,
chest clearance and actual mixed elbow/chest surface checks. Driver/constraint
signatures and the frozen profile are checked before mutation/keying.

Human-authored Quaternius CC0 Idle_Loop and Sword_Idle overviews were opened as
body-reference context, with six phases/five views each. Original quiet body
motion remains from the protected G checkpoint. Neither donor carries this
sword/shield; the new equipped arm fitting is a local correction, not an
original equipped retarget. [Source coverage](SOURCE_REFERENCE.json) preserves
the provenance and separates prior sampled coverage from this round's views.

Saved-loop measurements: elbow outward {elbow} m, elbow flex {flex} degrees,
sword elevation {elevation} degrees above the ground. The blade is an upward
diagonal. The original wrists/digits, pure hand skin, palm-relative sword grip,
bind/hierarchy, mesh bases, UVs, weights, materials, images, previous shape keys
and complete other native source channels remain protected. The left arm is
unchanged and source-checked; it has not received this new sword-arm control
chain. See the durable [unit rules](../../AGENTS.md) and
[control routing](../../POSE_CONTROLS.md) before future limb changes.

A passed the arm/source/hand checks but failed actual shoulder-wrap/torso
clearance. Its scene, helpers, logs and receipt were frozen before repair.
B adds a bounded 12 mm upward fitting shape key on the right shoulder patch.
The original collar, left side, back seam, old keys, base geometry, materials,
UVs and weights remain. The fitted cape is inherited kinematic motion, not a
new cloth simulation. Driver-expression truncation and an inherited anchor
assumption failure were also preserved before repair. The initial audit's
shared-triangle count was self-overlap, not penetration evidence; disjoint
frozen-weight chest and mixed elbow selections replace that incorrect count.

Thirteen actual saved-rig enforcement/refusal fixtures pass: failed R2 RED and
guarded B GREEN; unsafe requests without partial writes; combined swing/twist
bypass; off-axis elbow bend; hyperflex and alert refusal; disabled/widened hinge;
changed driver; and arm stretch. The 181 saved half-frame samples pass native
source/hand preservation, whole-chain guards, evaluated mixed elbow/chest,
named equipped prop/body/garment surface contacts, planted feet and loop seam.

All 270 unique native frames in complete game/quarter/side views were opened in
24 chronological banks, including closing frames against the opening pose.
Sixteen phase/baseline/close-up images were also opened. The elbow remains
outside the torso, sleeve/fist shapes stay coherent, and the joined rear cloak
has no newly observed separation. The quarter view has blade/head silhouette
overlap; actual named head contact checks are zero. The inner-shield diagnostic
offers limited hardware visibility and is not a fresh complete left-rig review.
Numerical checks and my visual self-review do not establish author approval.

Review the complete three-second loop, repeated twice at exact 30 fps:

- [Game angle](../../review/sword_alert_arm_guard_r3/alert_game_b.mp4)
- [Quarter angle](../../review/sword_alert_arm_guard_r3/alert_quarter_b.mp4)
- [Side angle](../../review/sword_alert_arm_guard_r3/alert_side_b.mp4)
- [Unobstructed elbow close-up](../../review/sword_alert_arm_guard_r3/proof_b/diagnostic_arms_true_side.png)
- [Rear cloak](../../review/sword_alert_arm_guard_r3/proof_b/alert_rear_045.png)

Selected native: `../../review/sword_alert_arm_guard_r3/candidate_b.blend`,
SHA256 `{m['candidate_sha256']}`.

These are local production guards, not universal clinical joint ranges. The
45–88-degree blade gate is a declared style assumption; the previous 60-degree
minimum was not an author requirement. Anatomical guards were not widened to
admit the failed pose. Named triangle surface crossings at sampled times do not
prove containment, penetration depth or continuous collision avoidance. Known
source garment/grasp/pommel/cuff layering remains disclosed in the manifest.
No fresh cloth simulation, independent review or realtime playback inspection
is claimed. Source render inputs, RGB/video inputs, opened bank/phase hashes,
native tests and packaged MP4s are pinned in the review receipts. Author verdict
on the corrected complete alert remains pending.
''', encoding='utf-8')
(H / 'CONTRACT.md').write_text('''# R3 acceptance matrix

| Required behavior | Actual path/check | Status |
|---|---|---|
| Point-up sword with natural elbow | Calibrated control chain, upward blade, outward elbow and evaluated mixed elbow skin; full equipped/unobstructed views | Proposed B, author verdict pending |
| Enforced controls | Native combined quaternion swing/twist drivers, one-axis elbow hinge, fixed location/scale, wire control rings and keyed curves | 13 saved native enforcement/refusal fixtures passed |
| Normal wrist/fingers/grasp | Original local source channels, 1018 left/993 right pure hand skin and rigid palm mount; named actual prop contacts | 181 saved half-frame B samples pass |
| Arm/body and cloak clearance | Disjoint mixed elbow/chest and named evaluated surfaces; bounded 12 mm right shoulder-wrap key after frozen A failure | 181 samples pass source-relative contact rules; containment/continuous contact untested |
| Preserve scoped approvals | New scene only; exact failed/approved native/media hashes, original body/left arm/rest/assets/source keys | Historical scopes retained; old R2/G 106/214 receipt files unchanged |
| Complete motion/recovery | 90 unique native frames each game/quarter/side; chronological banks and closing/opening comparison | All 270 frames/24 banks plus 16 proofs self-inspected; three exact 30 fps MP4s |
| Honest verification/approval | Exact opened hashes and actual native/visual limits; author corrected stance verdict required | PROPOSED; no auto approval or deployment |

R2 had zero arm constraints/IK limits/control shapes and an elbow 12 mm inward
with 115-degree flex. Its old checker reported no failures. Regression uses the
real saved source and native candidate mutations, not a mock constraint model.
It establishes local enforcement only, not an anatomical certificate or natural
motion verdict. Do not widen or reset guards to accommodate a failed pose.
The left arm remains frozen/source-checked, not newly controlled. Kinematic
cloak fitting is not a fresh cloth solve. Author corrected appearance is pending.
''', encoding='utf-8')
(H / 'INCIDENT.md').write_text('''# R3 elbow protection incident — correction proposed

Author rejected R2 A for a warped elbow/arm inside the model and requested proper
joint limits/control curves. Exact source/media/log/receipt remain frozen in
FAILED_R2_A.json. Source preview only; no installed game bytes/log applicable.

The actual saved six arm/wrist bones had zero constraints, no custom shapes and
no enabled IK limits. The builder rotated the deform upper arm directly. Its
checks selected forearm-dominant skin, preserving fist/bend but missing shoulder
swing/twist, outward elbow and mixed elbow/upper-arm sleeve skin. The passing
report did not establish the joint shape; visual self-review missed the defect.
Elbow12mm inward/flex115deg is independently reproduced in the actual source.
Initial shared-triangle intersections were self-overlap and are not penetration
evidence; the new disjoint mixed-skin checks correct that audit limitation.

Corrected B implements native constrained sword-arm controls, shoulder combined
swing/twist cone, single elbow hinge, fixed calibrated source anchors/unit scale,
unchanged wrists/fingers/palm mount, exact signature and pre-key gates. All13
actual saved-rig regression tests pass, including refusal without partial write,
native bypass attempts and deliberately disabled/widened/changed guards. Native
source/hand/body/left-arm and actual evaluated mixed elbow/body/prop/floor/seam
checks pass181 saved half-frame times. Driver truncation, anchor assumption and
candidate A shoulder-wrap failures remain frozen before their repairs.

B's bounded12mm right shoulder-wrap fitting key resolves A's named torso surface
crossings at sampled times while retaining source collar/back seam/base/oldkeys,
UVs and weights. This is inherited kinematic cloth, not a new cloth simulation.
All270 actual native game/quarter/side frames/24 chronological banks and16 phase
images are self-inspected; source-input/inspection/video hashes are packaged.
Original scoped approvals and old R2/G106/214 receipt entries remain unchanged.

The outward elbow/open bend and original fist now look coherent in the opened
views. Corrected quality remains PROPOSED pending the author's verdict. Rig
ranges are local production bounds, not clinical ROM; sampled triangle surfaces
do not certify continuous collision/containment. Left arm unchanged/source-
checked, not newly constrained. No sprite export/install/runtime/game/desktop.
Durable unit AGENTS.md/POSE_CONTROLS.md require calibrated tested control paths
before any future changed unprotected limb; no direct deform-arm pose edits.
''', encoding='utf-8')
print('GUARDED_B_COMPLETED_SCOPE_DOCUMENTED')
