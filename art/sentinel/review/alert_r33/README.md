# Sentinel alert idle R33

Separate alert idle requested after the author questioned the need for R32's
ready-to-attack idle. R32 remains optional and unapproved. Existing R27 level and
R31 direct up/down shooting approvals remain action-specific and unchanged.

The Sentinel stands upright with planted feet, holds the braced recurve beside
his left hip and slowly scans from side to side in an eight-second loop. Source
motion is original CC0 Quaternius UAL2 `Idle_No_Loop`, inspected separately as a
complete source sequence. Its primary horizontal turns at source sample indices
0/5/10/15/24/30 are spread across 0/1.6/4.4/6.4/7.4/8 seconds. Intermediate rapid
head-shake reversals are omitted after full-cycle review rejected their pace.
Amplitude is increased 1.5, head dipping/roll omitted, and yaw distributed across
torso 8%, neck 32%, head 60%. Monotone PCHIP interpolation and the measured donor
endpoint residual produce cyclic closure. UAL1 torso breathing supplies two
four-second cycles; legs, fitted arm local channels and original fingers remain
fixed. Upright base is the original native R6 source reset with a measured 3.2mm
whole-root floor correction.

Source checkpoint is `../idle_r32/Sentinel_Ready_Idle_R32.blend`, SHA256
`d830155a07efff65fec0b9845cc71e871871086aa43f96c1dbbaadf3bb782666`.
`CONTRACT.md` and the frozen workflow case precede editing. Build adds only
`Sentinel_Alert_Idle_R33`; preservation receipts bind all 174 previous actions,
protected mesh/rest/UV/weight/material/native mount data, and fresh native matrix
comparison to the saved candidate. Vendor recurve is dressed only in RAM using
the accepted R29 bow law, never baked into the saved scene or committed.

The initial low carry passed sparse body contacts but had a high elbow and
nearly horizontal bow; its recipe/base/probe are retained as rejected evidence.
The revised low bow is tilted 30 degrees with elbow more than 20cm below the
shoulder. The inherited relaxed right arm passed body contact but intersected
the actual quiver. Its base and native preservation/continuity reports are
retained as rejected evidence. The final right wrist is naturally aligned,
with hand at (-.34,-.12,.92)m and elbow slightly forward. Do not reuse an old
clearance pass as proof that a newly equipped pose is clear: the actual quiver
requires its own arm-surface check. Do not choose an IK solution on triangle
counts alone; inspect the elbow height and visible carry first.

The rejected full-key scan and receipts remain in `rejected_shaking/`. The
continuity checker also corrects quaternion sign ambiguity: q and -q represent
the same rotation, so world-matrix angular differences use the shorter equivalent
angle. Its original 359-degree artifact is retained as a rejected measurement.
`diagnostic.py` renders an unobstructed right-arm view with back gear hidden only
for that diagnostic; dressed geometry checks always include the actual equipment.

Reproduce headlessly with Blender 4.4:

1. `alert.py -- proof` fits the carry and renders six poses from three views.
2. `review.py -- coarse` probes the recipe before native baking.
3. `alert.py -- build` saves the compressed native action.
4. `review.py -- fresh` checks all protected source assets/actions and all 241
   saved frames against intended native FK, plus fixed channels and loop closure.
5. `review.py -- audit` checks actual dressed surfaces at all 241 native 30Hz
   frames: arm/body intersections, capped-volume containment, both arms against
   the quiver, bow/string against body/back shield/quiver except the 12cm grip
   region, bow floor clearance, nonempty sole selection and fixed local fingers.
   Joint measurements are diagnostics, not clinical anatomical certification.
6. `review.py -- clips` renders six fixed camera loops at 15fps, inclusive endpoint.
   `compose.py` encodes 8.07s GIFs with a 70ms endpoint hold and decodes every frame
   into complete contact sheets. Inspect those sheets before recording review.
7. `finish.py` binds inspected source/candidate pixels and measurements into the
   workflow case and unit tracker. `tools/animation.ps1 check --case` validates
   evidence integrity separately from author acceptance.

Final results are in `audit.json`, `saved_scene_audit.json`, `continuity.json`,
`media_audit.json`, and `visual_review.json`. Render inputs have exact hashes in
`review_inputs.json`. Static decoded sequences establish pixel inspection;
they do not claim GIF playback was watched. No continuous collision, cloth
simulation, all-strap validation, sprite/carrier export, installation or live game
test is covered. Author review of this alert idle remains pending.

Final candidate SHA256:
`36977208a595ac806cfc3ec88d08a52feaddd2690e1a3007b22b483e78ca3d31`.
All 241 native equipped samples pass selected arm/body/contained/quiver and
bow/string checks. Lowest selected sole is 0.00019977m; lowest bow vertex is
0.575987m. Calibrated wrist swing stays at 13.6561 degrees left and 0 right.
Native FK maximum matrix error is 9.54e-7, fixed local-channel error 7.87e-7,
largest shortest-angle native step 0.7011 degrees, and endpoint matrix error 0.
Six complete decoded sequences, their overview and the exposed right-arm
diagnostic were inspected as static pixels before sharing the preview.
