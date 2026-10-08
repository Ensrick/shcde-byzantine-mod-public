# R129 timing correction and bounded regression checks

R128 high/low previews took three seconds, longer than the author's newly stated
one-second target; R127 medium took 2.5 seconds. These files remain as evidence.
ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md were read before this correction.
The correction changes the whole-scene clock, retaining the complete action.

Duration regression: old medium 75 frames / 30 fps = 2.5 s; high/low 90 / 30 =
3.0 s. Candidates use 75 / 75 and 90 / 90 respectively, each exactly 1.0 s.
Full video decoding confirms six complete one-second repeats. Source hashes,
exact curves and meshes/shaders are checked; independent 19-phase evaluated
bone/mesh checks detect clock-dependent pose changes rather than assuming none.

The earlier 700 degrees/second diagnostic belonged to the slower timing. It is
not silently relaxed or reported as passing here. Uniform acceleration scales
the prior sampled peak joint speeds to approximately 1111 (medium), 1653 (high),
and 985 (low) degrees/second. These are timing-derived estimates, not newly
measured continuous velocities or clinical anatomy limits. Spatial joint bounds
and fist poses are retained. Whether the faster motion looks convincing needs
the author's review of the complete videos.

Cape cache playback accelerates with the full scene. A fresh fast-motion cloth
simulation and its contacts are outside this timing-only correction; inherited
armor residuals remain open. Nothing is installed, and the animation change
does not alter melee damage cadence or combat audio.
