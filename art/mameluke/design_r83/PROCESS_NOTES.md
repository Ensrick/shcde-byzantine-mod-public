# R83 save/reopen reporting failure

The first `build.py` passed its complete 65-phase equipped procedural walk and
saved the candidate, then its reporter accessed `r.name` on a removed RNA
object after `open_mainfile`. Blender invalidates all such references when a
scene opens. The source line shown in the traceback changed on disk while the
already-compiled job ran; the retained execution recipe restores the actual
old line. Keep that recipe, exact logs and candidate hash in `reporter_failure/`.

This is a reporting failure, not evidence that saved geometry passed. The
corrected build resolves all objects by literal known names after reopen.
`recover_saved.py` independently freezes the original sources and fingerprints,
reconstructs the expected complete adapted posture, and compares all 65 phases
of the already saved file. It does not resave it or infer checks from the log.
The separate actual shield/garment/leg check runs afterward on that saved hash.

Hardening: never read even `.name` from a previous-file RNA object after reopen.
Use recorded plain strings or immutable semantic names, then reacquire objects.
Compact action fingerprints retain complete source signatures without copying
huge arrays into each round. These checks preserve checkpoints; naturalness
still requires full native multi-angle author review.
