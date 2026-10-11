# R103 discovery failure

Before this isolated candidate, guessed R93 `check.py` and `render.py` reads failed. Actual source filenames were discovered with `rg`; `check_render.py` and `check_fractional.py` were read. No scene, installation or runtime changed. The read-failure record is preserved in `_work/read_failure.txt`; original tool output remains in the chat. Failure guides were reread before proceeding.

This diagnostic introduces no pose or physics repair. Preserve any later failed logs/candidate before a correction; never overwrite an existing job log.

## Reproduced teardrop/lance contact failure

Expected: R100 gear follows the approved R93 forearm carrier through the full
medium thrust with unchanged native motion and no added surface crossings.
Observed: all nine teardrop styles cross horse head/bridle surfaces during
frames11..26.5 (32 integer/half phases each). All seven small round styles and
the original native round have zero measured crossings. This is an offline
equipment compatibility failure, not a failed live installation or rejection of
the author's original approved round-shield animation.

`checks.json` preserves the per-phase actual narrow-phase results;
`contact_summary.json` groups the targets. `teardrop_horse_contact.png` exposes
horse head armor and bridle emerging through the teardrop board at native
frame24 from three cameras. Full-action six motion-view phase sheets and close grip
views were inspected, not merely the triangle counts. The largest sampled sum
was4951 crossing triangle pairs at frame23.5; pair counts are diagnostics, not
penetration depths. Nine painted patterns share the offending shape.

Source SHA, candidate SHA and original geometry/shaders/UV/weight signatures are
in receipts. Before/after append and a fresh saved native reopen preserve both
rigs, carrier/weapons and all33 protected evaluated actor surfaces byteexact
at201 phases. Existing source controls and left-elbow hinge remain unchanged.
No pose, attachment, shape or physics correction was stacked onto the failure.
Original source and isolated diagnostic candidate are preserved together in the
readback-verified external backup, alongside logs and render evidence.

Root cause supported by evidence: the larger lower teardrop area enters the
horse's head region along the approved small-round carrier path. The static
packaging and walking checks did not cover this action; a walking contact pass
must not be generalized to attacks. Positive hand/strap grasp and contained or
continuous contacts also remain uncertified. There is no claim of a universal
fit method or new anatomically validated animation.

Gate: **BLOCKED teardrop + medium lance**. A separate coupled shield-arm or
equipment-fit correction needs complete source-preserving guards/contact
regression and author review. Do not hide the collision, disable horse contact
targets, silently remove the shield, or promote this diagnostic as production.
Small-round zero-crossing samples do not close author/export/game gates.

A later metadata-only patch failed its expected-line check before applying.
`_work/patch_failure_01.txt` preserves the failure and confirmed original lines.
Failure guides were reread; only the owned wording was corrected. No native
artifact or measured result changed.
