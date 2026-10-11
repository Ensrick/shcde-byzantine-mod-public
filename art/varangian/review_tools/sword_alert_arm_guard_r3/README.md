# Guarded sword/shield point-up alert R3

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

Saved-loop measurements: elbow outward 0.118–0.120 m, elbow flex 78.690–79.890 degrees,
sword elevation 50.553–52.333 degrees above the ground. The blade is an upward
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
SHA256 `8d0af31304bdd0d68c775850f3af412bfcfbab1e6a59274a505933ea891965bc`.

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
