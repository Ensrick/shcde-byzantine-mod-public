# R10: close rest shape, continued steady-wind motion

Actual evaluated cape at the recovered equipped pose919:30.13 mm RMS /
109.63 mm maximum difference from entry,524.13 mm/s RMS on intended playback
time. The unchanged guard rejects it. Quarter start/end, side start/end and
rear start/end production renders were inspected. The cloak is visually much
closer to rest, with small changes in rear folds; the remaining numeric motion
is not yet a clean join. Preserve the source232c41c3…, all caches, production
probe and rejected_r10_settle_audit.json. No game files were changed.

R11 changes only the native cape's wind weight:0 at rest, smoothly1 during
the cut, back to0 by source115, then gravity/damping through the slowed late
recovery. This is a force envelope, not manipulated cloth output. The accepted
body/rig/fastening actions and clock are reused byte-identically. Native banner
inputs are unchanged and were simulated independently by the production recipe;
their three complete caches, conforming print and weighted-pendant actions are
preserved. They must remain byte-identical. The original R10 scene/cache is
isolated before any copied Blender modifier/cache disposal.

## Setup audit: configured damping was clamped

The first R11 setup stopped before a bake because its assertion expected the
recipe's requested air12. The failure is preserved in the separate setup-failed
folder. Direct read-only inspection of actual saved R10 source at1/325/595/919
shows **air10**, Blender4.4's RNA hard maximum; mass0.300000012, quality12,
collision quality8, native Wind5/noise0. See native_settings_r10.json.

This is a reproduced configuration/reporting defect, not evidence that the
cloak physics were already12. R7/R9/R10 historical receipts record requested
configuration and must not be rewritten. The new recipe explicitly preserves
the source's effective10 and checks actual values. Changing wind is the sole
physics correction. Always log requested and evaluated settings separately,
and stop on an unexpected clamp instead of claiming it reached the requested
value. Native source metadata is evidence, not sufficient proof of real settings.
