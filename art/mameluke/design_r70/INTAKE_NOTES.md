# Intake execution notes

The first read-only sampler was stopped because the sixteen-shield master
re-evaluated expensive appearance modifiers on every transform-only sample.
Only the Blender process matching this owned intake script was stopped. No
source scene was saved or changed. Its exact recipe is retained as
intake_initial_slow.py.txt; the initial mam_r70_intake logs are historical.

The revised transform-only sampler disables mesh viewport modifiers in memory
after recording the unmodified scene inventory and confirming the initial
complete rig pose is unchanged. No modifier drives the observed armature pose.
The final adaptation must check native geometry with its real modifiers enabled,
and compare the actual donor rig samples in a fresh original scene. This
inventory optimization is not a geometric/contact verification.

A stale RNA name access after reopening was also corrected before retry: use
the recorded rig-name string across scene boundaries. No animation candidate
had been created or accepted by either inventory attempt.
