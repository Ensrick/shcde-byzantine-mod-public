# R77 additional contact audit: hidden donor torso selection

The new shield audit stopped before testing its first pose because it correctly
refused a hidden chest target. The candidate was not rewritten. Its saved native
hash remains `a0000f9124982c7862d2c60a400b2eecdc510ed5de11f037a8177292bcfab546`.

The inherited name `Cataphract_Varangian_Torso_R1` is the hidden source of the
current visible `Mameluke_Dark_Metal_Lamellar_R8`. The original right-arm guard
uses that donor as a diagnostic chest envelope; it is not the visible final armor.
`visibility.json` inventories the actual saved production states and modifiers.
The failed script/logs were copied to the round's local output before correction
as `shield_check_failed_visibility.py` and `mam_r77_shield_failed.{log,err}`.

The RED assertion was `assert not ob.hide_render` on the old hidden name. Change
only the audit target to the actual visible armor, keeping that assertion, the
>90% torso weight selection, equipment visibility and intersection tests intact.
No mesh, pose, source approval, shader or contact threshold is changed. The
corrected audit must cover both the original and candidate full loops. Later
receipts establish the actual result; this document does not assume it passes.

Reviewer: Sol, self-review. Read ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md
before correction. This is a local audit-selection defect, not author rejection
or in-game evidence. Native review and all deployment/game states remain pending.

GREEN: the corrected complete source/candidate audit passes 146 samples, each
using 474 actual visible torso-core triangles and 13,443 actual horse triangles.
No shield surface crossings were found. Exact samples are in shield_contacts.json.
The saved native hash above is unchanged. This resolves the audit-selection
failure only; the native action still needs the author's visual verdict.

## Final receipt's guessed helper path

The first metadata finisher stopped before writing case.json or changing tracking:
it guessed a bulk_surface.py location rather than using the actual imported helper
path already captured in render_receipt.json. Native/visual/media inputs remain
unchanged. Its recipe is retained locally as finish_failed_guessed_dependency.py.
The command mistakenly continued into packaging after Python failed; the earlier
`Mameluke_R77_Alert_Lance_Idle_Review.zip` is retained as an incomplete metadata
archive, despite correct CRC/hash verification of its present entries. Do not use
that archive as the final hand-off. Its exact recipe/receipt are retained locally.

Correction: resolve and check the actual imported helper fingerprints, run the
finisher alone, and only after success run packaging. Packaging now requires the
complete case and all dependencies before writing a distinct `_Verified.zip`.
No fallback or dropped geometry test. This is metadata dependency failure, not
animation failure. Read both engineering review documents before correction.

Final delivery uses `_Final.zip`, with case/dependencies checked and the archive's
own hash receipt kept outside it. The intermediate `_Verified.zip` also remains
as history; its root recipe included an earlier archive receipt. Use only the
`archive` pointed to by the current external package_receipt.json for hand-off.
