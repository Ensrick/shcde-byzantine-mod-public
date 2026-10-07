# R111 - cape + round shield, relaxed mounted idle

The approved cape on the approved R28 relaxed idle, played through the native
idle table (71 entries x 150 ms) at 30 fps over 320 samples (10.67 s), blending
linearly between entries as R58 did. Adapter
`candidates/shared_mount/idle_relaxed_r111.py`, built with
`run_cape_action.ps1 -Shot idle_shot -Folder cape_idle_r111 -Aim idle_relaxed_r111`
(shield clearance 0.02 m). **3D-APPROVED, author 2026-10-06: "Excellent!"** Not exported or installed.

The cape scripts now take any cycle length (`COUNT` on the adapter; refit,
loop, probe and composer read `cycle_samples`, default 120). No GIF for
cycles longer than 120 samples; the MP4 is the review media.

Elbow guard: contacts already in the approved R28 phases are accepted up to
the worst measured on those unedited phases; everything else stays strict.
Loop from cycle 1 (`loop_cycle_probe.json`): shield/arms/horse/quiver/spear 0,
armour peak 277, deviation 97 mm. Fresh-file audits pass (raw and loop).
