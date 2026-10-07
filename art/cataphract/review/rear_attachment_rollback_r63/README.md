# Rear attachment rollback R63

Separate restoration preview requested by the author on 2026-10-07. Restore the earlier R50/R52 rear armor motion rather than inventing new physics. R59 and all withdrawn experiments remain untouched. Only R7 and its matching trim change initially; the existing cape is retained subject to fresh collision checks. No export or deployment.

## Restored source and checked scope

R7 is the exact earlier native heavy-walk loop used by R52, SHA-256
f23275a0e726f29e86ac4f777da1e67b1507102b58a2acbf8d674721121d012c.
The earlier sewn mask has 2,072 vertices versus R59's 2,292: 220 additional
anchors are undone. No new Cloth settings, smoothing or collision pushout are
introduced. The matching leather strip is rebuilt using its original boundary.
R6, the cape, plume, horse/rider motion and other visible gear are unchanged.
36 protected visible surfaces plus both complete rigs match at 129 integer
frames. All saved rear coordinates match the restored loop within float precision.

The completed-surface checks found zero contained horse-body points and zero
leg intersections across 33 armor samples, zero cape/armor crossings or cape
under armor over 128 integer samples, and zero native right-arm guard failures
at 129 frames. Additional checks cover 32 half-frame leg and 128 half-frame
cape samples, with zero triangle pairs. These are sampled checks on this
steel/mace/small-round/Black assembly, not all variants or continuous proof.

The restored upper rear surface reaches 49.396 mm from the horse, exceeding
the newer fitted-shell 46 mm heuristic by 3.396 mm. This is a reported fitting
flag, not a relaxed threshold or a claim that all fit checks pass. The earlier
spacing is retained because this preview specifically restores it. Author
movement/appearance review remains required. The R59 original and withdrawn
R60-R62 experiments are not overwritten.

## Reproduction

Use reproduce.ps1 from the repository root with Blender 4.4 and Python with
NumPy, SciPy and Pillow. Each stage was run separately for this review; the
new convenience wrapper was not rerun end to end. It restores source arrays,
assembles the isolated scene, checks contacts, renders both complete 3.2-second
views, and composes media. The contact gate reports the fit heuristic separately.
No sprite export, runtime edits, install or game launch.

## Direction and process lesson

The earlier general complaint about movement following the horse was withdrawn.
This is the subsequent, separate clarification: "No I meant this flank adjustment
is undoing a much earlier change." This preview restores the actual old rear
cache and attachment classification, rather than reviving R60-R62 or modifying
mass, damping or gait. Compare old source, current assembly and selective rollback
before treating a request to undo as permission for a fresh physics redesign.

## Completed visual review

Both complete64-frame production sheets were inspected, plus full-size flank phases0/64 and quarter64. The earlier rear drape is visible, with the original lower curtain shape and moving cape. No obvious leg breakthrough or disappearing equipment in the shown samples. This is static sequence inspection, not animated playback observed by the agent. Each GIF contains64 frames at20fps for3.2 seconds. review_receipt.json binds the source, candidate, contact checks and media. Author verdict pending.

## Author verdict, 2026-10-07

**3D-APPROVED shown walking restoration.** Author: "Excellent. What do we have next". author_approval.json binds this verdict to the exact scene and both GIFs. Recorded fit heuristic flag remains unchanged. Next: check/transfer the current armor attachment into the approved R54 canter without changing its gait or approved cape/plume style; then lance melee and remaining actions/loadout combinations. No sprite or game approval inferred.
