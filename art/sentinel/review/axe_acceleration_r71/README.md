# R71 accelerating horizontal preview

Current task is preview timing, as clarified by the author. No installation or
runtime change is included. The protected R53 path is coherently retimed from
2.2 to 1.6 seconds to match the unchanged approved R70 overhead preview.

Source: `D:/CodexArtReviews/sentinel_axe_sweep_r53/Sentinel_Axe_Sweep_R53.blend`,
SHA256 `83daa247fbe7da72f152dc6ded2a06ac35389d060db31fe220e74d0090e62421`,
action `Sentinel_Axe_Sweep_R53`, frames 1–67 at 30 fps. Existing source/look and
motion provenance are recorded in the R53 README/approval and source_motion.
The latest author direction supersedes that earlier approval's timing only.

The complete candidate is saved outside the checkout at
`D:/CodexArtReviews/sentinel_axe_acceleration_r71/Sentinel_Accelerating_Horizontal_R71.blend`,
action `Sentinel_Accelerating_Horizontal_R71`, frames 1–49 at 30 fps.
`timing.py` defines the smooth monotonic whole-body mapping and exact endpoints;
`retime.py` uses the existing all-channel retimer with original-key priority.
Read INCIDENT.md for the retained failed first bake and exact coverage limits.

`render.py` wraps the immutable R70 renderer, changing only the sweep source and
64-phase grid in memory. Its independently evaluated action/actual export pose
and all 40 original digit checks remain active. Cycles, original materials,
R65 colour depth, native camera, shadow and mask finishing remain unchanged.
The preview renders pattern one at all eight facings; this is not a complete
seven-shield release bank or compiled-runtime playback claim.

`preview.py` builds 64-frame / 1.6 s four-view horizontal and side-by-side overhead
GIFs from those actual native finished pixels. GIF delays alternate 20/30 ms to
represent aggregate 40 Hz. Complete decoded sheets, retiming and timing reports
identify the review candidate. Author preview approval and any later export,
installation or corrected live acceptance are separate stages.
