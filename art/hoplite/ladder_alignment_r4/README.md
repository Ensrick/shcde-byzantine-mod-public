# Hoplite ladder centering correction

Author's live verdict: the approved 30-degree climb is "Much better!" but he is
"displaced off to the side by about the width of the ladder". This is a bounded
sprite-placement correction. The approved motion, outfit, all atlas pixels,
vertical pivots, native per-rung movement and runtime remain protected.

Read-only Blender measurement of the exact accepted scene and first climb pose
finds that the R3 whole-rig tilt about the guide's ground anchor moves the pelvis
0.593590 m forward, relative to its original horizontal anchor. The existing
57.37 px/m renderer and 0.9 display scale project that shift to 21.672 pixels in
diagonal views and 30.649 pixels in side views, reversing sign on opposite
facings. It is zero in the two views along that axis. This magnitude matches the
author's report. Restore that horizontal anchor using a constant per-facing
`pivot_x` adjustment; retain every other frame-table field verbatim.

The original native archer climbing sprites were inspected as a placement
reference, separately from our approved preservation checkpoint. Native climb
also has its own facing/rung/ascending-versus-descending offsets. Those remain
untouched: canceling the entire native offset would erase the native rung path.
This correction removes only the extra static displacement introduced by our
tilt. Its amount is a measured integration correction, not a live alignment
measurement. Exact ladder centering remains subject to the author's playtest.

`measure_anchor.py` opens the accepted source read-only; `prepare.py` adjusts
fifteen complete climb tracks (fourteen appearances plus default), checks all
1,440 rows, regenerates their manifests and inventory, and runs the original
full decoded package checker. Only 31 metadata/inventory files change; all
362 remaining Hoplite files compare byte-identical. The maximum applied shift
error is below 1e-9 pixels, and each facing's phase-to-phase and rung-to-rung
displacements stay unchanged. Runtime PreviewChecks use a copy of the current
installed DLL, preserving other chats' runtime work.

The before/after eight-facing sheet and two complete side-view cycles are in
`../review/ladder_alignment_r4_2026-10-02/`. They use actual delivered pixels and
pivots. The green line marks the original body anchor, not a native ladder rail.
This is an integration correction to approved art; there is no new model or
animation to export.

Run from the repository root, using Blender 4.4 and Python with Pillow/numpy:

```powershell
blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hoplite/ladder_alignment_r4/measure_anchor.py
python art/hoplite/ladder_alignment_r4/prepare.py
python art/hoplite/ladder_alignment_r4/review.py
pwsh -NoProfile -File art/hoplite/ladder_alignment_r4/check_runtime.ps1
python art/hoplite/ladder_alignment_r4/make_installer.py
pwsh -NoProfile -File art/hoplite/ladder_alignment_r4/install.ps1 -DryRun
pwsh -NoProfile -File art/hoplite/ladder_alignment_r4/install.ps1
```

Installation is art-only with the game closed; its own receipt records the
backup and exact hashes. The game is never launched by these commands. No
sprites require re-rendering. Preserve the R3 source and export unchanged.
