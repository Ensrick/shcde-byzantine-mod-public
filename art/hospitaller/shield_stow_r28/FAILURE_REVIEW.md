# R27 Floating Shield Investigation

State: FAILED author review of R27 storage; R28 PROPOSED, issue remains open
pending review of the exact corrected media. No installed version is involved.
Reviewer: Sol (ChatGPT Codex), self-audit, 2026-10-07. No independent reviewer.

## Contract

| Requirement | Evidence / remaining gate |
| --- | --- |
| Shield rests against horse front-left flank | Saved surface probes and matched three-angle Cycles proof; author verdict pending |
| Pick up the shield from that actual stored position | Upper-rim approach, transfer to existing held grip; complete motion review pending |
| Keep accepted sword/scabbard angle | Original carrier action/world transforms protected in fresh-open audit |
| Keep shield geometry, scale, UVs and appearance | Original mesh/UV/weight/frozen-key fingerprints; semantic materials/images check |
| Preserve saddle palms, feet and unrelated body motion | Only LeftArm/ForeArm/Hand rotations in frames 84-110 may change; all other native basis channels checked |
| Do not change lance, dismount or deployment | Lance transform audit; no dismount edit, sprite export, install, game or desktop operation |

## Reproduced Cause

High confidence code defect, not a physics/HDR hypothesis. R27 `build.py` derives
the pre-pickup shield matrices from the corrected frame-101 forearm delta.
It preserves transfer continuity but never measures storage support against the
horse. Thus moving the pickup arm also moves the supposedly horse-stored board.
The source's visible board top is 2.354815 m, and the measured nearest shield
assembly sample is 0.306279 m from the selected horse/barding/saddle supports.
Zero triangle crossings had not proved contact: a floating prop also has none.

The source scene, de329f76 recipes and R27 media are retained unchanged. Source
and every derived scene/report/media hash are recorded in the case manifest.
Collection is offline from immutable scene files; no live-game log/session exists.

## Narrow Correction

R28 fits the visible board plus original rear straps/handle rigidly to evaluated
horse/barding/saddle surfaces. Local -Y is the inspected painted front, Z the
long axis. It retains native shape and scale, sets the upper edge near the saddle
and finds the outward placement from actual surface rays, rather than hand pose.
The board remains horse-relative through frame 101. Its rear fittings supply
the support; the board face is not falsely declared flush with the curved horse.

The hand approaches the upper rim from its existing flat-saddle-palm orientation,
using the 134-vertex/20-face original palm calibration. A separate continuous
transfer reaches the original held assembly and original body pose by frame 111.
This is kinematic pickup authoring, not a physical strap or grasp simulation.

`support_check.py` reopens both actual sources. It must reject R27, accept the
candidate's static support, and reject a deliberately injected 0.20 m outward
gap. `audit.py` inspects half-frame native poses and integer board/body crossings.
The former validates the specific support defect; the latter does not certify
complete cloth clearance, containment freedom or universal human joint limits.

## Open Risks

Inherited frozen mantle/cape folds, body/cloth/weapon contacts and early moving
appearance remain separate unresolved defects. The corrected contact is reviewed
for the selected triangular kite look only, not all three shield shapes. Native
game timing, sprite rendering, install and in-game acceptance are out of scope.
The other stored shield variants require their own surface fitting before final.

C's fresh support regression is RED on R27, GREEN on C, RED on the injected gap.
The preservation checks pass for the stated coverage. Body/cloth clearance does
not: 22 integer pickup phases retain board/body crossings, including hand
contact not excluded from the test, and seven have board/mantle crossings.
The static support complaint and these remaining moving-contact defects are
reported separately. No issue or whole-action approval is closed here.
Do not promote this correction to whole-action approval or overwrite R26 angle
approval. Dismount still needs a separate review against the revised handoff.
