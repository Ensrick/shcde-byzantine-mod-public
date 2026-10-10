# R85 scope rejection / R86 full outfit

Author: “No, replace the entirety of the body armor with scale mail outfit. The entire body minus the head.”

The R85b native and review are preserved at the hashes in intake.json. It was never installed. Its checks protected its chosen torso-only scope but did not check the full outfit requirement. The incomplete visual result is rejected, not approved. R86 must identify and replace the complete below-head armor ensemble using the downloaded human-authored scale outfit; retain head/helmet, original body proportions, grip, equipment and motion.

Baseline RED: the current visible body inventory still contains the original lamellar armor and patterned body garment outside chest/back; actual R85 images and native preserved. Candidate coverage, fitted-surface checks, original-pose preservation and all-facing native visual review required. These do not replace author approval or certify all other action banks.

## First full outfit fitting failure

Actual native renders were nearly opaque black because the camera was inside a massively oversized garment. Native bounds diagnosis reproduced the failure: garment bind coordinates reached about 67m; original worn body is roughly 1.4m high.

Cause: appending the donor objects did not immediately evaluate their original unlinked parent hierarchy. The recipe used the incoming object's unevaluated matrix_world, not the exact original donor world matrix captured while the entire original scene was loaded. The preservation checks correctly protected original geometry/joints/actions, but only finiteness/nonempty geometry was checked for the added garment. That did not prove fit.

Correction: use the hash-frozen original donor scene's measured world matrices; enforce bind-size and evaluated rider-envelope gates. Resolve authored sleeve and shoulder components explicitly, remove original donor cross-belts and waist pouch/belt (current Mameluke design already removed belts), and give the lower coat riding-thigh skinning. Original fingers are not changed. The failure native and unpainted renders remain in the local output folder; exact recipes, receipts, diagnostics and logs retained in failed_first_fit/.

## Misclassified donor hem fragment

Complete native eight-facing review revealed a small stray triangle beside an arm. Actual production camera ray casting identified the new Torso donor's component56, original face2522/vertices1934–1936. Its original donor z bounds are -0.003065..-0.002845, at the lower rear coat hem, not an arm. The broad component49..108 sleeve range incorrectly included hem/belt/collar fragments, placing them on the upper/lower-arm chain. Bounds/finite/weight checks passed but did not establish anatomical region identity.

R86c changes the resolved sleeve set to components57..60 and73..108; it leaves lower hem/belt/collar fragments on their actual trunk/thigh region. The R86b native, actual render bank, composition, scripts, receipts and ray-pick evidence remain preserved. Regression checks compare actual stored skin groups for the original negative-z garment components, including visible component56: the old added garment puts them on arms; the corrected garment puts them on legs/trunk. Original meshes, hands, joints, shader networks and animations remain unchanged. No painted pixels or finger adjustment.

A composition attempt ran before the final full renderer receipt replaced its earlier quick-render receipt; its stale SHA gate correctly refused. After the renderer completed, the exact same composition gate passed. No scene or hash tolerance was changed to bypass it. Future dependent steps wait for actual process completion and the complete12-frame receipt.

## Misclassified donor hem fragment

Complete native eight-facing review revealed a small stray triangle beside an arm. Actual production camera ray casting identified the new Torso donor's component56, original face2522/vertices1934-1936. Its original donor z bounds are -0.003065..-0.002845, at the lower rear coat hem, not an arm. The broad component49..108 sleeve range incorrectly included hem/belt/collar fragments, placing them on the arm chain. Bounds/finite/weight checks passed but did not establish anatomical region identity.

R86c changes the resolved sleeve set to components57..60 and73..108; it leaves lower hem/belt/collar fragments on their actual trunk/thigh region. The R86b native, actual render bank, composition, scripts, receipts and ray-pick evidence remain preserved. Regression checks compare actual stored skin groups for visible component56: the old added garment puts it on arms; the corrected garment puts it on legs/trunk. Original meshes, hands, joints, shader networks and animations remain unchanged.

A composition attempt ran before the final full renderer receipt replaced its quick-render receipt; its stale SHA gate correctly refused. After the renderer completed, the exact same composition gate passed. No scene or hash tolerance was changed to bypass it. Future dependent steps wait for actual process completion and a complete12-frame receipt.

The incident prose contained both original Windows1252 and later UTF8 smart quotes. Raw original bytes are preserved outside the repo; the owned incident is normalized to UTF8. This was a documentation encoding issue, not a model change.
