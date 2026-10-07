# R53: stop the rear crown ballooning - 2026-10-07

Author: "The armor resting on the rump should not be blasting up like a bubble
when the horse moves." R52 fixed a detached trim fragment but did not answer
this complaint. R51's pointwise armor/body gap measurement did not certify the
whole visible silhouette or the naturalness of its deformation.

## Candidate

Use the actual R51j body and cloth arrays with the R52 continuous trim. The
horse geometry, skeleton, gait, rider, materials and R6 front cloth stay intact.

Fit a croup frame to 118 high, central, non-leg-weighted horse spine vertices.
This differs from the rejected R51g transform over a broad 538-point deforming
hip patch. Express the resting R7 crown in this croup frame, fair its reference
surface locally, then solve a single support profile across the whole stride.
284 crown vertices keep this constant shape. A smooth vertical band (reference
z 1.23 to 1.39 m) blends back to the old fitted sides; this candidate preserves the lower haunch fit. The rejected whole-region
trial did not establish a sufficiently close fit; it is not proof that every
possible whole-hind rigid fitting method is impossible.

The profile is solved once, using nearest-surface clearance constraints at
vertices, triangle edge midpoints and centroids in all 32 captured phases.
This includes whole-body clearance; it never changes the horse to hide the
problem. The final candidate has a maximum effective static profile change
of 92.2 mm from the old phase-zero garment. Its movement with the croup is
rigid in the fully stabilized crown; it does not inflate each frame.

There are 91 cloth-boundary pins. Their stabilization weight is exactly zero;
their phase paths, all 1,326 free curtain vertices and the entire R6 front
cache are byte-for-byte unchanged. No new cloth bake is necessary for this
candidate, because no cloth target or attachment moved. New native physics
would be required if a later change moves those pins.

Tail trim is rebuilt on the same 44 boundary edges in the corrected garment.
R13 closure/arch geometry, materials and original carry arrays are preserved
exactly. A per-vertex barycentric garment carry was tested and rejected: it
introduced tail-closure leg contacts. The original attachment cleared the
actual horse at all 64 sampled phases and is retained.

## Rejected probes

- `rejected_whole_shell.py`: attempted to rigidify all 836 resting vertices.
  Required a 361.6 mm profile change and tripped the size guard. Not adopted.
- `rejected_vertex_only_shell.py`: checked corner vertices only. Those corners
  cleared the body, but native subdivided faces crossed it (up to 143 pairs
  among the documented comparison phases). `before_after_cached_contacts.json`
  records this rejected result. Do not use that cache.
- The earliest clay check had an incorrect even-thickness Solidify setting
  and original instead of native baked face topology. Its spikes were a
  diagnostic-driver defect. The final `check_clay.py` reads actual baked faces
  and uses the same SIMPLE subdivision / fixed outward thickness as R51.

`make_shell.py` now constrains triangle interiors as well as corners. A static
profile clears the whole stride rather than expanding whenever contact occurs.

## Verification and review

`motion_preservation.json` verifies unchanged free/front arrays and crown shape
in the fitted croup frame at 32 integer phases. Old crown vertices travelled
up to 148.5 mm relative to that frame; the new fully stabilized crown has
zero shape travel to numerical precision. This metric is not author approval.

`cached_shell_contacts.json` checks native-face SIMPLE subdivision and 4 mm
outward shell against interpolated cached horse positions at 64 phases. The
full scene's `contact_audit.json` instead checks the actual posed horse with
nearest-normal plus three-axis parity containment and triangle overlaps for
R7, the continuous trim, and both original R13 pieces at those same 64
integer/half-frame phases. Empty
R51 setup PASS lines are not evidence. The renderer refuses review media if
its rear-armor/trim/R13 gate fails. Other equipment is outside this gate.

Review both before/after full 0.8-second gallop clips at matched cameras and
phases, plus the native material stills. Source rear seam (89.9 mm) remains
unclosed; the GIF must expose the real wrap. No sprites or game deployment.
Author approval remains pending until he judges this complete action.

## Reproduce

From the private worktree, use headless Blender for `make_shell.py` and
`check_clay.py`. Then from the shared repo root:

```powershell
$r53 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r53'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r53/render.py" -Tag codex_mameluke_r53_crown_review
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r53/compose.py"
```

Inputs are frozen in `case.json`; outputs are on
`D:/CodexArt/shcde-mameluke-design/design_r53/`. No R51/R52 source overwrite.
`render.py` reuses the R52 recipe in memory, replacing only crown coordinates,
trim derivation; tail-accessory carry remains unchanged; it redirects receipts
into R53. Backup verification covers recipes, evidence and output data/media.

## Process correction

For this model, verify the full resting crown silhouette in a body frame,
with rigid/free region labels and source-body comparison. An average fixed
gap at a few anchors cannot prove that a complete garment rests naturally.
A shape-stability test must accompany contact checks; contact-free inflation
is still a defect. Sample actual native faces after all modifiers, including
face interiors. Preserve the validated hanging-cloth pins when changing only
the supported crown; verify that preservation rather than assuming it.


### Tail-carry regression

`rejected_r13_carry_render.py` and `rejected_r13_carry_contacts.json` retain
the failed attachment recipe and its actual before/after checks. Original R13
pieces: zero actual containment/crossings across 64 phases. Derived closure
carry: up to 90 points inside and 173 leg-crossing pairs; arched leather stayed
clear. That carry is rejected. Its native frames/boards are preserved only in
`D:/CodexArt/shcde-mameluke-design/design_r53/rejected_r13_carry/`.

Earlier R51 notes reported five closure points inside using their old probe;
the actual R53 full-scene before check, with parity plus evaluated surfaces,
reports zero. Keep the check methods/scopes distinct rather than treating old
counts as a continuing accepted clipping budget.

The final review uses fresh `final_crown_*` filenames to distinguish it from
the intermediate preview. `final_review.py` is an optional expanded original
vs corrected accessory check and game-camera renderer; the main `render.py`
also renders the game camera and checks every rear piece itself.

Applying this crown profile to idle, walk and other gaits remains future work;
this round is the complete 0.8-second gallop with the bow-shot upper pose held
at its source capture time. Check consistency at gait transitions before
exporting the whole unit. The source rear cloth loop seam remains open.


The final reproduction gate samples the evaluated rear assembly, including both
unchanged R13 pieces, rather than assuming that an attachment transfer inherits
the original contacts. Do not promote intermediate `crown_*` previews with the
rejected R13 carry. Use `final_crown_*` media and the latest `contact_audit.json`.

## Final result

The completed native run rendered 120 images. All four evaluated rear assembly
pieces have zero sampled containment, surface crossings and leg crossings at
64 phases. Complete 16-frame side, rump and game-camera stride sheets were
visually reviewed, along with matched before/after closeups. The supported top
has a steadier silhouette; author review is still required. These checks do
not certify untested gait transitions or close the source cloth loop seam.

`review_receipt.json` records the review scope and fresh comparison media.
`rejected_accessory_comparison.json` retains the earlier failed R13 transfer
comparison; it is not the final assembly audit. `backup_receipt.json` records
the verified archive after packaging. Nothing has been deployed to the game.
