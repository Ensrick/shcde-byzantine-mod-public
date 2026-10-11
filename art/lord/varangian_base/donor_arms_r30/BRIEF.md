# R30 coherent waist and donor arms

Author report 2026-10-11: belt does not bend naturally with armor; skirt beneath it juts out walking; remove oversized Quaternius sleeve and use complete donor armor arms/shoulders. Follow-up: current appearance is massively improved. Preserve that baseline.

Source commit efd8845007. Native R29: C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend, SHA256 d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d. Original lower skirt motion authority remains R27 as recorded in R29. Failed fit and native renders retained. No installed scene changed.

Allowed: belt/padding coherent local waist skin; declared upper skirt attachment; lower-torso waist skin blended back to unchanged chest above1.12m; align only waist belt/padding skinning mode with adjacent linear armor; replace exposed source sleeve/arm visual surfaces with actual armor donor geometry, fit its shoulders/arm skin to the protected arm rig. Keep original source skeleton/fists/wrists/joint controls, paired mace mount/grip, current raw torso/helmet/body/legs/materials, raw skirt shape and lower-panel motion unchanged. Do not deform source hands, transfer weights from the whole body indiscriminately, shrink the garment or cap lower leg weights.

| Requirement | Verification |
|---|---|
| Improved current stature/appearance | Native preserved mesh/material/action signature against exact R29 |
| Belt/padding follow contiguous waist naturally | Matched phase whole-walk views and shared anatomical skin seam tests; not rigid single-bone binding alone |
| Skirt top does not jut through waist | Actual seam measures plus whole-cycle side/rear/front review; preserve lower panels separately |
| Donor arms/shoulders replace giant sleeve | Identify source anatomy and provenance before extraction; nonempty selection and native fitted multi-angle views |
| Original hands and weapon grip | Existing R26/R28 guards at half frames; no raw hand/rig/control edits |
| No new holes/detached elbows | Complete source-aware shoulder/elbow/cuff coverage and actual visible mesh review |
| Reproducible anti-regression | Baseline fails meaningful test first, candidate reopens/passes, failures retained |

No cape rebake, new action, sprite export or game installation in this fitting round. Cloth stays hidden/preserved pending accepted fit. Root integrates changes; donor and waist agents investigate independently in owned audit folders.
