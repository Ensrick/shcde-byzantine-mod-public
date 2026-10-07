# Hoplite dig arm-drive failure review, 2026-10-07

Incident/work item: U-HOP-02 remains OPEN. Entry and empty recovery are proposed
for author review; complete loaded digging, fill, export and live acceptance remain
open. Installed B4 is retained, as recorded in APPROVALS.md and DIG_CURRENT.json.
This is an offline native-animation correction; no game session was launched,
no installed bytes were replaced and no new live log is claimed.

Author report on R25: "You're bending the body, not utilizing the arms at all.
Don't stop until the arms are what's shoving the shovel into the ground more."

## Acceptance contract

| Requirement | Check/evidence | Current result |
| --- | --- | --- |
| Arms supply downward shove, elbow travels from rear/high to chest/front | Actual D rendered loop plus native contribution audit | Observed in reviewed views; author verdict pending |
| Root, pelvis and spine remain approved p14 during this isolated entry | Same saved-action full/half regression on R25 and D | R25 RED, D GREEN |
| Preserve approved source start/end and correct palms/fingers | Native full/half contact, finger and endpoint checks | PASS; source untouched |
| Right whole contact fixed; left only documented axial travel | Frozen recipe, independent dynamic-contact audit | PASS; prior conditional human slide authorization recorded |
| Original bounds, lengths, rests, scales, feet and back shield | Reopened fingerprints/anatomy/mount checks | PASS in recorded scope |
| No added exposed-skin triangle identities in existing distal selector | All109 native poses against p14/R24 history | D PASS; inherited source joins retained |
| Complete connected entry and return, equipped review | 54 D sampled images, phase sheet and full timeline | Root and independent pixel review; no full digging approval |

## Failed baselines and reproduction

R25 B checkpoint commits81a53ca4/e69c2f24 remains reproducible. Scene SHA:
77aca94b2b11170b0ffa4f9916c27ee24904353b82596c23bb6a2e93e646e704.
The read-only candidate_body_regression.py compares actual saved full/half body
matrices with p14. It fails the held-body contract on R25 with maximum basis
error0.324265 at frame43. D passes the same tolerance2e-5. Captured RED/GREEN
receipts are body_regression_rejected_r25.json and body_regression_candidate.json.
Previous anatomical/contact passes did not measure the requested arm contribution.

R26 B also had eight half-frame radial deviations up to0.0023 degrees beyond
an original limit. A0.05-degree solver selection margin stays INSIDE unchanged
limits. C passed those checks but added left upperarm skin9/188 near entry and
214/215 in recovery. Actual109-frame mesh checks caught these despite no obvious
sampled exterior defect. C scene/receipts remain in ignored out/.

## Findings and narrow correction

| Finding | Severity/confidence | Correction and verification gap |
| --- | --- | --- |
| R25 used30-degree additional lean and8cm hip drop to lower the tool | High, source and author report | Hold source body; measure arm residual and inspect actual D pixels |
| Fixed wide lower contact cannot reach ground with held torso | High, target-specific reach derivation | Use previously allowed natural axial LH travel; retain original orientation/fingers and exact source endpoints |
| Native keys at wrist boundary overrun between keys | Medium, reproduced saved half frames | Interior selection margin; original bounds and tolerances unchanged |
| C left girdle timing creates transient upperarm/armor contacts | Medium, actual evaluated triangles | Delay left clavicle by up to2 degrees; D109 native mesh poses remove every added identity |

D scene SHA: cf96ebe7535d0b36eae0f035366579ce01f29df54f8fd1bc663c6b6b1457c555.
Its right motion is unchanged by the sleeve correction: elbow drops22.23cm,
humerus swings94.81 degrees, and blade vertices enter7.32cm below the ground.
Root/pelvis/spine remain source throughout. Tool, right full contact, LH contact
orientation and all fingers stay protected; only explicit left axial travel varies.

## Review and remaining verification

Root self-review covers all54 final D sampled images. arm_motion_review independently
reviews the same actual D pixels and hand strips. arm_drive_audit independently
measures217 source/body/contact/anatomy samples; grip_kinematics_audit checks all109
native distal mesh poses and protected invariants. Their receipts pin candidate,
source, recipe and helper hashes. These are distinct technical/pixel reviews,
not author approval or universal human-anatomy/collision certification.

Mesh coverage excludes proximal upperarm joins, intersample/half-frame mesh,
penetration depth and nested geometry; inherited sleeve/source skin contacts remain.
Right-view shield hiding and dirt patch are render-only; front34 stays equipped.
Original p14, repaired master, history, installed B4 and other accepted actions are
unchanged. There is no approved shared dig bank or new sprite/game installation.
Loaded lever/lift/toss, reverse fill and actual author/live acceptance remain open.
