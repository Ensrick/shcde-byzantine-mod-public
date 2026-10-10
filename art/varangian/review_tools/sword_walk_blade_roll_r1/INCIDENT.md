# U-VAR-01: static blade roll / contact-gate investigation

Reviewer: Sol/Codex self-audit,2026-10-10. No independent audit or author acceptance implied. Installation state: none.

Author report: "Rotate the blade in his hand so it's not flat side out and up". Contract: visibly turn the broad face upright while retaining sword origin/axis, right-arm/finger pose, sword geometry/materials, proposed shield carry and protected scenes. Only the equipped walk still is in scope. Full gait, fresh cloak solve, export and game acceptance remain open.

## Preserved evidence and earliest failure

Source300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3. Initial preview.py failed its all-pairs-zero assertion before rendering. Failed helper copy, render.log, worker identity and failure_record.json retained. preview_r2.py tried90/75/65/55/45 and negative rolls; all failed the same blanket gate. R2 failed helper, roll_trials.json, render_r2.log and worker/failure record retained. No image or scene was produced by those failed candidates. Logs were collected after owned workers exited, not while changing; exact hashes in REVIEW_RECEIPT.json. No installed/game log was involved.

Observed fact: original unmodified sword/closed hand already has565 actual handle surface pairs. Thus the baseline itself fails a zero-contact gate; that gate conflates intentional grasp with unsafe equipment intrusion. Initial checks missed this because the original paired hand regions were not classified. High confidence reproducible helper defect; no claim about live game behavior.

Actual grip_audit.py follows evaluated native meshes/triangles and maps each overlap to weapon material/local longitudinal bounds plus actual skin weights. At90degrees there are540 handle pairs and70 gold pommel-rim pairs. Gold pairs occupy z[-.052788,-.047319], adjacent to the pinky grip; none involve steel blade or crossguard. Actual contacted skin vertices are at least96.78percent weighted to right hand/fingers. `Varangian_Armour_Shown` is a visibility group, excluded from anatomical weights. Intermediate75/65degree candidates also contact backing/torso; those remain failed and are not selected.

## Narrow candidate correction and regression

New preview_r3.py, failed helpers unchanged. Exempt only the actual paired handle triangles inside local z[-.055,.049], or gold pommel-rim triangles inside z[-.055,-.045], and only when all contacted actual skin vertices have >=.95 right-hand/finger weights. Every blade/crossguard/other region or weighted arm contact remains unexpected. All raw pairs are retained in contact_classification.json; no blanket hand/arm waiver.

Baseline RED:565 original intentional handle pairs rejected by the failed zero-pair assertion. Candidate actual path: both source and90degree native evaluated meshes are classified; original565 and proposed540handle+70pommel are intentional, unexpected0. Named torso/backing/head/shield surfaces0, floor minimum.363593m. The retained75/65degree trial diagnostics still fail because non-hand backing/torso contacts are disallowed. These controlled still checks do not certify an entire animation.

Origin error0m, axis error1.72e-7, geometry hash unchanged, all bone basis matrices except the previously proposed left upper-arm adjustment unchanged (max error0). Crossguard turned as part of the complete sword, no geometry reshaping. Actual material/render route is composite_review/render.py, pinned by hash. Four front/side/quarter/grip native stills self-reviewed after successful render. Source/previous shield report unchanged after process exit.

## Acceptance matrix and limits

| Condition | Evidence / state |
|---|---|
| Broad face upright, edge visible front | Four native stills self-reviewed; author verdict pending |
| Preserve grip line, right arm/fingers and source mesh | Native matrix/hash checks pass at frame15 |
| Avoid non-grip sword contacts with named surfaces/floor | Actual triangle-pair region checks pass at frame15 |
| Keep proposed shield carry and protected scenes | Prior shield matrix reused; source/prior report hash stable |
| Complete sword and axe walk / cloth / runtime | Deferred, open; no approval or install |

Containment, palm pressure, unseen wrist anatomy, all-frame clearances and fresh cloth remain untested. Existing source hand/pommel overlap is explicitly retained, not called collision-free. Rollback: source scene and prior stills remain byte-identical. Next acceptance is author visual verdict on this still, followed by complete-loop preparation/review. This self-audit follows ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md without closing U-VAR-01.
