# R36 saved attachment review

Protected R34 source SHA: `5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4`.
Recovered R36 candidate SHA: `cdb25411dbff1e25f38385335c4c17edc46187f20c59330aaf3e6dd451e56a48`.
Both remained unchanged. This reviewer saved no native scene, ran no cloth
solve, and rendered nothing. All native checks ran headlessly.

## Actual saved baseline

`focused_v1/preservation_replay.json` records121 actual original actor phases,
bit exact against the persisted native source actor authority with the same
complete visible selection. It checks world vertices, actual loop triangles
and complete rig poses. Actor half phases and vertex normals were not part of
this focused comparison. Its121 raw cape samples and120 declared linear half
samples match the saved replay within1.238e-7m. All8 native pins follow the
protected spine targets; maximum pin error is3.725e-9m and independently
reconstructed target error is0. UV/material, stored native keys and original
2mm Solidify recipe match their captured source authority.

`focused_v1/baseline_contacts_summary.json` consolidates all121 actual integer
contact rows against all34 nonempty actual equipped surfaces. The gate is RED:
2,096 exact triangle pairs across86 phases, all against
`Lord_R30_Scale_shoulder_l`. Every hit maps to the same unpinned upper quad:
source IDs140/141/177/178, rows3/4, columns29/30. All33 other targets have zero
sampled crossings. The full upper strip, including row5-to6, and the whole
garment shell were checked without contact exemptions. Input edges of that
quad are30–36mm across and75–79mm longitudinally; native motion largely
preserves those lengths. This supports investigating physical mantle density.

The focused runner reached its internal570s assertion after flushing all121
contact rows and before its final summary. The original `failure.json` remains
unchanged. Consolidation validates the complete phase/object inventory using
those actual rows and separately rechecks candidate/source byte hashes. It
does not fabricate evaluations or turn the runner exit into a pass.

## Render subdivision probe

`subdivision_probe_v2/probe.json` records a rejected in-memory Catmull Clark
level1 modifier before the original2mm Solidify, on only the new cape. Its
actual shell contains8,322 vertices and16,640 triangles. Across the five
comparison phases240/270/300/330/360 it found19 exact pairs: phase270 has8
neck/upper-chest-guard and4 left-shoulder pairs; phase330 has7 left-shoulder
pairs. The other comparison phases have zero. Because the probe is RED, no
further121-phase scan was run. This smoothing probe cannot be promoted as a
contact correction: it introduces a neck-guard crossing.

The v1 probe stopped before contacts because modifier insertion changed the
existing Solidify's `is_active` UI flag. V2 records that sole insertion change,
restores the original UI flag, and requires every physical Solidify control to
remain exact. Native keys/action/raw samples stayed unchanged, the temporary
modifier was removed, and native source/candidate bytes remained exact.

The conservative global-bounds prefilter retains original triangle IDs before
the frozen exact predicate. A separate reviewer reproduced all525 frozen R35
RED pairs across34 objects, matched48 randomized comparisons, and retained
the inclusive boundary pair(1,1) at5e-9m separation. These are predicate
regression checks, not a natural-drape certificate.

## Open checks

Full saved static preservation remains OPEN: the600s broad audit preserved the
fresh source state/control capture but did not complete the paired candidate
capture. Reuse those preserved source authorities; do not recapture them.
Source-state file SHA is7aeca9acbe09dd5a90801b93e3ad3856f3023e00b738bc1e19fc8f5343ddd4a7;
source compact-controls SHA is1d8efea38c1bd4bffcab3a424fbab1a3956431bb933da80d34ac60d2a37ae391.
The compact capture separately omits the studio-world NodeTree animation
binding; material animation absence and rig rest data retain their documented
coverage.

The real recorded loop seam is34.13699mm and remains OPEN. Sampled crossing
checks do not prove continuous collision clearance, coplanar clearance,
closed-volume containment, naturalness or author acceptance. No candidate is
export-ready or installed through this review.
