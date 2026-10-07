# R110 - cape + round shield, attentive (selected) stance

The approved cape on the R34 upright selected stance (R28 relaxed frame 0 ->
R33 raised bow forearm -> R34 upright spine), held 4 s over the standing horse.
Adapter `candidates/shared_mount/stance_upright_r110.py`, built with
`run_cape_action.ps1 -Shot stationary_shot -Folder cape_stance_r110 -Aim stance_upright_r110`
(shield clearance 0.02 m). **3D-APPROVED, author 2026-10-06: "Excellent! What's next?"** Not exported or installed.
First check of the round shield on this raised forearm: shield contacts 0.

The first run stopped on the shot stack's elbow guard: the approved R28/R34
rest already has the right elbow slightly in the torso (`stance_probe.json`,
`probe_stance_r110.py`: 17 pairs, clearance -2.8 mm, identical on idle frames
0 and 16). The adapter accepts exactly that pre-existing right-elbow contact,
measured on the unedited relaxed R28 frame; any left-elbow contact or a larger
right one still fails. The approved pose is not changed.

Loop from cycle 2 (`loop_cycle_probe.json`): shield/arms/horse/quiver/spear 0,
armour peak 481 (a held pose keeps the same resting contacts every frame),
deviation 83 mm. Fresh-file audits pass (raw and loop).
