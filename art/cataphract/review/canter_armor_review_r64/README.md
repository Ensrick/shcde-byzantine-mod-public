# R64 canter armor review

Scoped baseline audit and separate candidate on the approved R54 canter. R63 walking approval does not approve a canter transfer. Current native canter rear attachment already matches the earlier hanging-panel rule: both R50 walk and R53 canter have 1,782 free rear vertices. Canter has three additional sewn vertices; do not paste a walking cache into it.

Only the horse head armor fitting changes. Its original completed surface overlaps the horse during the canter: the baseline has 23,441 contained point observations, with a worst depth of 22.926 mm. The source R9 mesh, UVs and weights stay intact. A smooth local rest-normal offset is added before its original armature, capped below 40 mm. Final factor is 1.10, maximum 39.216 mm at 631 vertices. The reused local field is frozen in `inputs/poll_fix.npz`; the unapproved R57 body armor is never used.

R54 gait, rider, horse, both original armor-panel solves, trim, cape and plume remain unchanged. Build compares 37 other visible surfaces and both rig poses at all 129 integer frames. Source hashes protect R54 and the approved R63 walk separately.

## Evidence and review boundaries

Read `build_canter.json`, `gate_receipt.json`, `half_sample_contacts.json`, `media_receipt.json` and `review_receipt.json` for the exact candidate/results. `baseline/` preserves the original analysis; `attempt_105/` preserves the earlier trial. Factor 1.05 cleared integer containment but left four head/horse triangle pairs at half frame 26.5, so it is not the final candidate.

The additional fractional-frame diagnostic exposes an existing rear interpolation limitation: six triangle pairs at 4.5 and 78 at 6.5, identical in original R54 and the candidate. These fall between the original 40 fps sprite samples. The candidate retains the approved rear motion; **the half-frame leg test is not a pass**. Any future interpolated export must resolve this before acceptance. Independent 46 mm fitted-shell flags also remain recorded on the unchanged original panels (59.000 / 110.897 mm); no tolerance was relaxed to hide them. This is an original-sample preview review, not continuously collision-free motion certification.

The 20 fps GIFs span the complete 128-frame / 3.2-second cloth period, with the 32-frame / 0.8-second canter repeated four times. Fixed quarter, side and rear cameras show the whole horse. Timestamped sheets contain every displayed frame. Record what was actually inspected; a static sheet is not real-time playback evidence.

Shown canter 3D-APPROVED 2026-10-07: author “Excellent! Next?”. See `author_approval.json` for the exact scene and media hashes. Approval covers the shown original-sample assembly; existing fractional rear contacts and fitting flags remain unresolved. R63 walking approval and previous R54 cape/plume approval remain valid within their scopes. No other loadouts/actions, sprite export, installation or game testing are performed.

## Reproduce offline

Run `powershell -File art/cataphract/review/canter_armor_review_r64/reproduce.ps1 -Render` from this repository. Needs Blender 4.4, Python with NumPy/SciPy/Pillow, and the original R50/R53 setup scenes and R54 preview/cache at the hash-protected D: paths in `common_r57.py`. The wrapper runs one owned headless Blender job at a time. `inventory.py` resets the pointer to the baseline; always follow it with `build.py` before candidate checks. Preserve sealed receipts/media before rerunning, since the round's outputs are reused.

For the final fitting-only adjustment, analysis can reuse `attempt_105` results **only after exact equality of all unchanged dumped surfaces and horse geometry at all 33 samples**; it recomputes R9 containment and uses fresh Blender triangle/cloth/guard checks. Without that explicit option, analysis recalculates every surface. `unchanged_analysis_reuse.json` records this boundary. The reproduction wrapper defaults to full analysis.

See `changes.md` for the acceptance matrix, baseline failure, protected behavior and single-agent self-audit. Stages were exercised separately; the wrapper itself is not evidence of a fresh end-to-end rerun.
