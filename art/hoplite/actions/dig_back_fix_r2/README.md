# Hoplite dig shield fit R2 — 2026-10-03

Author rejects R1 shield placement: "The shield is floating over his back."
R1's rigid torso-relative matrix did not establish a physically close back mount;
zero triangle intersections also missed the excessive gap. Keep its forward-knee
correction and every body/finger/tool/soil motion unchanged while refitting the
board. Source: `../dig_back_fix_r1/dig.json` and current approved star-shield scene.

R2 fits one fixed `spine_03` socket over all15 actual native poses using actual
posed cuirass surfaces. It translates/reorients the existing board; no geometry,
size, material, body action or timing changes. It recenters the board toward the
back and rotates it to sit nearer the armor's slope. The central back-board
bearing probes average203.06mm from the cuirass in R1 versus39.68mm in R2;
R2 maximum56.49mm. Those probes are distinct from upper-rim ray gaps. The whole
curved board cannot have one uniform skin gap; its edges extend beyond the torso.

Fit checks use164 actual back ray anchors and45 central proxy bearing probes, with
shield/body/helmet/shovel triangle pairs checked at all15 held native poses:
zero candidate crossings. An initial rim-only fit was visually discarded because
the middle of the board still hovered. The final score therefore measures the
central bearing region separately. These sampled checks are not continuous
collision, surface containment or a general anatomical certification.

`render.py`, `compose.py` and `verify.py` reuse the inspected R1 implementations
in this separate folder, with only explicit R2 paths/action names. The new
preview covers game/side/rear, the complete dig loop, reverse fill, and matched
R1/R2 comparison. Source R1 review is preserved as rejected shield history.

Reproduce headlessly,2CPU threads:

1. Open `art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend` with
   `--python art/hoplite/actions/dig_back_fix_r2/fit.py`.
2. Open the current `art/hoplite/shield_icon_candidate/star_pattern_round2/scalloped_star/hoplite_scalloped_star.blend`
   with `--python art/hoplite/actions/dig_back_fix_r2/render.py`.
3. Bundled Python runs `.../dig_back_fix_r2/compose.py`.
4. Open `out/hoplite_dig_back_fix_r2.blend` with `--python .../dig_back_fix_r2/verify.py`.
5. Bundled Python runs `.../dig_back_fix_r2/freeze.py` to freeze the current evidence.

Shared human body animation is unchanged from R1; the new R2 bank includes this
revised equipment socket. See `art/shared_motions/HUMAN_MOTION_HANDOFF.md`.
**Review candidate; not approved, exported or installed. No game launch.**
