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
