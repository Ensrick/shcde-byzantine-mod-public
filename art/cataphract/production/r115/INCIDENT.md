# R115 production-preparation incidents

## Finisher affinity A, 2026-10-14

Observed: committed e59c4fcd54 finish_rest.py stops on line11 at
`SetProcessAffinityMask`, before opening or writing any image. Traceback is an
AssertionError. Failed source is retained under
`_work/failures/finish_affinity_A/finish_rest.py`; raw Blender renders and source
are unchanged. No installation, config, dependency or game log changed.

The native calls lacked ctypes prototypes: Win64 HANDLE and SIZE_T arguments
must use pointer-sized types. The narrow correction is a typed native wrapper
with an actual GetProcessAffinityMask readback, retaining fail-closed CPU bounds.
affinity_regression.py executes the original failed AST guard first, then the
new actual native helper on its own process. No mock OS API or another process
is used. Rendering/finishing outcomes remain separate from this execution guard.

Required: old guard RED, typed guard/readback GREEN; resume the same raw images,
verify all mask/shadow/pivot outputs and inspect the complete action. The original
source approval and full-unit/game integration states do not change.

## Forward cap transfer A: numerical fit is not appearance preservation

Native trial29ca23ba passes201 half-frame proximity checks (left6.03mm,
right8.03mm), preserving original fists/actions/weights/UVs. Actual matched front
and side inspection shows that mapping absolute posed cuff coordinates through
the reference hand frame changes the original bracer silhouette and exposes too
much of its brown backing. **Agent visual rejection; do not propagate or export
this trial.** Original source, saved A native, all media/logs/receipt/checks remain
at their existing paths; recipe and records also retained in
`_work/forward_cuffs/rejected_A`.

The next separate B test maps only the approved fitting displacement through the
actual anatomical forearm frame and the source skin inverse. Original source
surface positions form the base, so a different wrist pose cannot transplant the
reference's whole bracer pose. Keep the same complete-distance, exact-hand,
native-source and matched visual gates; a numerical pass alone cannot promote B.

B native b417bed1 and its complete checks/logs remain preserved. Left6.03mm
passes; right17.96mm fails the unchanged10mm proximity gate. B is not promoted.
Next C retains delta-only transfer and uses the wrist frame for the right-side
displacement while keeping the left forearm mapping. The proximal surface stays
based on its original position. Full gates and visual review remain required.
