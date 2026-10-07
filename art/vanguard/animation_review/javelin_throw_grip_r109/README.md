# R109 — spare shafts corrected through the approved throw

R85 is the source for the full-body throw, shield wrist, fingers, right palm
socket, animated right javelin and release. Its accepted motion originates in
the CC0 Quaternius UAL2 OverhandThrow and retains R84's release-peak retiming.
Release is source frame 58 at 40fps; preview flight hides at frame 62. These are
art-source events, not proof of native carrier release-phase routing.

The author's R105 grip approval supplies the actual shaft-line targets in the
original left hand. R85's spare objects are bone-parented but independently
animated: their hand-relative mounts move during the action. Copying an idle
mount, or adding one constant object-origin offset, does not preserve the grasp.
Fit each source-phase shaft to its declared target, perpendicular to its own
axis, and retain every source rotation/scale/visibility channel. Translate only
the two spare location tracks. A constant longitudinal shift of 23.26mm/106.22mm
keeps their lower ends about 65mm above the floor over the sampled action.
No geometry, body, shield, wrist, original fingers or throwing channels change.

Reproduce with headless Blender 4.4 and `../victory_dig_r70/run.ps1`:
`inventory.py` on R85; `build.py` on the hash-frozen R85 input; `verify.py` on
the saved candidate. Inputs/output hashes are in manifest.json. `build.py`
refuses an existing output. Fit at eighth-frame phases and independently verify
sixteenth-frame phases; surface contacts cover quarter frames. Preserve the
original source scene and source actions, rather than editing the approved file.

`render.py` produces fixed-camera complete Cycles clips with the sprite
configuration's lighting. Run separate views via `-ScriptArgs` from a
PowerShell invocation, not an external `pwsh -File` array argument (which
silently dropped the additional views in the initial probe). `compose.py`
decodes every GIF phase and compares quantized pixels and timing. `grip_review.py`
compares source/candidate from the same palm-relative cameras; shield-hidden
views are explicitly diagnostic and never alter the saved model.

Two verifier mistakes were retained in ignored local logs: the first compared
the source's saved release frame against the candidate's entry-frame constraint
influence; compare both at frame 1, then verify influence/visibility at every
sample. The second assumed the small leather wrap was the grasp surface.
`grip_section_probe.json` shows the actual grasp is on the wooden haft around
local z=0.26m, outside the wrap's -0.06..0.056m span. Measure actual material
regions before asserting contact labels. Shaft-line fitting uses the wrap's
coaxial geometry only to identify the cylindrical center; it does not imply
the hand should grasp that wrap.

These are local preservation/contact checks, not universal anatomy or continuous
collision certification. Grasping hand/finger surfaces are excluded from triangle
intersection rejection; original hands remain exact. Full visual review and the
author's verdict are separate. No sprite export, native migration, game launch,
desktop control or installation in this round.
