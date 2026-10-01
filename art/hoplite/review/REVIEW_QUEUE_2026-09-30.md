# Hoplite review with the approved current look

Author, 2026-09-30: "Ok, let's review all the animations one at a time with the new model's look".

Use the approved trouser-matched sleeves, team-coloured shoulder coat/skirt/shield,
and brushed-steel helmet for every package. Render equipped 3D through the atlas
path. Present one action, wait for its verdict, make any directed corrections,
then proceed. No full sprite build or game install during this review.

The [approval ledger](../APPROVALS.md) is authoritative. Keep motion greenlights
when refreshing the look; pending appearance media does not reset them.

Latest author steering, 2026-09-30: proceed to unapproved actions. Skip accepted
motions rather than presenting them for another approval. All installed melee
heights and both moat actions were reaffirmed as good in game. The author then
requested the jog explicitly and suggested Quaternius's free animations.
The jog was rejected for bounce. The run gait was accepted subject to slower
cadence and a lower carry; round 2 is the current preview, followed by backward death.

| Order | Action | Current review status |
|---|---|---|
| 1 | Walk, with halfway poses | **APPROVED**, current look and B3 motion: "Walk is excellent", 2026-09-30; `walk_round2_2026-09-30/` |
| 2 | Idle / alert | **APPROVED** motion; skip repeat review |
| 3 | Relaxed rest D3 | **APPROVED** motion; skip repeat review |
| 4 | Melee level | **APPROVED in game**, author reaffirmed 2026-09-30; skip repeat review |
| 5 | Melee upward | **APPROVED in game**, same verdict; skip repeat review |
| 6 | Melee downward | **APPROVED in game**, same verdict; skip repeat review |
| 7 | Dig | **APPROVED motion in game**; shovel/dirt brightness polish open |
| 8 | Fill (reverse dig) | **APPROVED motion in game**, author reaffirmed 2026-09-30; same prop brightness polish |
| 9 | Backward death | Awaiting review after the prioritized jog |
| 10 | Backward death with arrow | Awaiting review |
| 11 | Forward death | Awaiting review |
| 12 | Celebrate / cheer | Awaiting review |
| 13 | Jog / run | **CURRENT REVIEW**: B3 jog rejected as too jumpy; round 1 `Sprint_Loop` gait accepted conditionally. `run_round2_2026-09-30/`: slower 900 ms cycle and lower right-arm/spear carry, awaiting revised verdict; not installed |
| 14 | Ladder climb | Awaiting review; game integration remains open |

The ladder-destruction fall is missing and cannot be reviewed yet. The requested
smoother/slower melee is an unfinished improvement to existing attacks. Keep
those gaps visible; do not silently label them finished after this review.
The shovel and carried dirt were too bright (author, 2026-09-30); track their
material/render correction separately from the accepted dig/fill motions.

The walk's 1.2-second cycle is the inferred Pikeman movement cadence, not a new
live speed measurement. Clips include both its native and halfway poses.
