# Next Lord cloak correction

Current review is the fixed-triangle R36 native cape on exact approved R34.
Use [FIXED_NATIVE_RESULTS.md](FIXED_NATIVE_RESULTS.md), not an earlier R35,
recovered R36 or dense18 scene. The finished saved checks establish original
static/motion preservation and zero actual shell/body crossing pairs at all
121 integer walking phases. Natural drape and author approval remain separate.

The remaining temporal failure is real: native 600–720 has a 169.464 mm
maximum / 32.075 mm RMS wrap gap. Eight attachment points close exactly;
the peak lies at row 58, column 0, mainly along the wind axis. The wrap would
imply 10.168 m/s at 60 fps, compared with native neighboring motion below
roughly 1 m/s in the endpoint measurement. Do not hide this by changing
playback speed, choosing a single still, removing the cloth or claiming a loop.

The independent NumPy diagnosis measured all 439 available 120-interval
windows after frame 240. Best actor-aligned window 480–600 still has
83.805 mm max / 27.853 mm RMS seam. The best arbitrary start 472 does not
match the protected actor's starting clock and still fails the 12/4 mm
selection thresholds. A window switch would need a fresh saved candidate,
contact/static/media evidence; it would not solve the remaining failure.

External diagnosis: `attachment_review/fixed_loop_diagnostics_v1`, numeric
receipt SHA256 `707d713a84356254ce832ded88ffb7145f76e2c97292601d08580d60a2ac8ee0`;
explicit-unit velocity summary SHA256
`8a1fdccac5f79662ac299fcde40dba3f09d92727034649fbb57326c98a9afbbb`.
The later `FINDINGS_AND_TEST_PLAN.md` supersedes its preliminary air-damping
suggestion; no new solve or changed physical profile has been performed.

For a bounded causal probe, change **wind strength 2 to 0 only**, leaving
every other native setting, fitted rest, fixed triangles, actual animated
colliders and pins unchanged. This is diagnostic: **the author requires
headwind during movement/attack, so a wind-disabled result cannot be promoted**.
Measure the same aligned cycles, endpoint velocities and drape. If forcing
explains the failure, restore visible headwind in a separate controlled trial.
Alternatively test bending damping 0.1 to 0.5 alone, without increasing
bending stiffness or adding broad rest goals. Keep failed outputs distinct.

Do not apply the complete Cotton preset as an assumed fix. Its particle mass
is about 490 times the current coefficient and its bending stiffness about
83 times larger. Those are native solver settings, not calibrated wool
measurements. The Icon Bearer R85 history also records curling with tiny mass
and increased drag. Keep air damping 1 initially, isolate changes and inspect
the entire garment before spending another full bake on a coefficient guess.

Preserve exact R34 and the current zero-crossing checkpoint. Any new solution
must repeat actual input/native/saved connectivity, attachment, replay,
equipped-contact, static preservation and complete multi-angle video checks.
Do not move original equipment, reshape the body/fists, weaken the contact
gate or silently filter raw samples. A deliberately edited cloth loop would
be a separate disclosed derived result requiring fresh geometric/temporal
verification; it must never be mislabeled exact native cache.
