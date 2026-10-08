# R129 headbanging: source review failure and R130 correction

Owner/reviewer: Sol (ChatGPT Codex), self-audit, 2026-10-07. U-BOR-02 stays open.
This is a failed **3D preview** review, not an installed/live-game report.
No game/session log or installation is involved. Source commit: `228fafdc`.
Exact R129 scenes and videos are retained and hashed by the R129 manifest.

Author report: “He's headbanging, can you keep his head looking at the target
while he does it. The speed is looking better”. Keep the one-second timing and
all existing non-head movement/equipment; correct the gaze in all three heights.

| Requirement | Correction/check | Remaining acceptance |
| --- | --- | --- |
| Head follows target through complete action | Native neck/head rotation overlay; 121 saved phases with target error below 0.8 degrees | Author's complete-video review |
| Retain improved speed | Actual equipped clocks and full videos remain one second | Author's visual verdict |
| Preserve body, limbs, fists, spear, horse and shield | All non-head bones/curves exact; nine equipped phases preserve all other visible vertices | No new in-game claim |
| Preserve geometry, joint connections and textures | Original native mesh/material inventory unchanged; neck/head local location and scale unchanged | Static production view review |
| Do not alter runtime or deploy unapproved art | Separate candidates and previews only | Later export/install scope |

## Observed and reproduced

P2, high confidence: head world orientation inherits the existing chest turn
and lean. The faster timing exposes a large forward/back nod. R129's preservation
checks correctly established unchanged poses but never measured target-facing
gaze. Reopened original native actions show about 49, 58 and 50 degrees of
deviation for medium/high/low; `saved_audit.json` records baseline RED and
candidate GREEN with the same diagnostic.

P2, high confidence: equipped scenes render `BR_R89_Display_*` shape-key meshes.
Their dormant rider rig stays in a fixed pose. A direct edit to this dormant
rig would not correct the preview. The source is edited first, then measured
native skin deltas update only the rider's arms/face and upper-body display
captures. Exact original source/capture coordinate correspondence is required.

## Diagnostic traps preserved

The first read-only inventory assumed lowercase `head`; that assertion failed
before any art mutation. Its log remains locally in the wrapper's scratch logs.
Named inspection resolved the rider's actual `Head` and `neck_01`.

An initial capture selection also matched horse meshes because the horse has a
`Head` vertex group. Those native deltas were exactly zero, and no horse pose was
changed. The initial receipt is preserved under `_work/`. The final selector
requires the rider's actual parent/armature ownership; only the two rider display
meshes are changed. Saved checks explicitly protect horse vertices.

## Narrow fix and coverage

The editable action distributes target counterrotation between neck and head;
all other native rotation channels stay exact. The five-meter target is a
review-space aim assumption. Full preparation, delivery and recovery remain.
Fingers, source guard bounds, joint locations, scales, models and materials are
unchanged. A separate fresh reopening verifies the complete sampled motion and
equipped protected surfaces. The original sources remain the rollback path.

This is a self-audit, not an independent review. Sampled gaze checks and static
views are not clinical anatomy validation, continuous collision tests, all-facing
export or real-time gameplay. Existing cloth is retained, not freshly simulated;
inherited armor crossings remain open. The author reviews complete corrected
videos before sprite export/deployment. No issue is closed by these diagnostics.
