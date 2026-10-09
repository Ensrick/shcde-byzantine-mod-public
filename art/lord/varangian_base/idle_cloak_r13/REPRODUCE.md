# Reproduce the softer idle cape

This is one cloth correction, not new Lord posing. Resolve the approved source
from `REVIEW.md` and verify its SHA256 before starting. Original files and R12
review receipts remain unchanged. Use headless Blender4.4,2 threads/job and fresh
output directories/log tags through `art/lord/animation_review/run_review.ps1`.

Run `preflight_space.py OUTPUT_ROOT` before heavy writes. The reserve gate is
2GiB; it refuses the full D drive. This run recovered to
`C:/CodexArtBackups/lord-varangian/idle_cloak_r13`. Existing D inputs are retained
and read-only. No delete, move, drive cleanup or unrelated data changes.

1. Run `native_softness.py` on the approved original scene, `-Mode` containing
   `drag OUTPUT_ROOT/native_drag_v1`, then independently `soft .../native_soft_v1`.
   The exact frozen native recipe is hash checked. Both simulate840 steps,
   three warmup loops, identical33 pins/colliders/flat rest/materials/body motion.
   Preserve the raw archives and effective scripts. No wind/noise.
2. On each saved native scene run `measure_native.py`; saved RNA settings and
   runtime descriptions are recorded. Python `compare_native.py R12_ROOT R13_ROOT`
   verifies archive hashes and records chest-relative hem observations. Those
   observations are diagnostics, not a naturalness test or author acceptance.
3. Render baseline and native trials with `render_fabric_proof.py` into separate
   proof folders. Inspect the5 matched poses. These are native pre-seam trials;
   do not misrepresent their gaps as the author's already sewn R12 preview.
4. Run `../audit_return_cloth_r10.py` on the soft native scene. **Await successful
   exit and read its matching complete receipt** before `close_position_loop.py`.
   The closure reuses the frozen R12 guards unchanged, including the2mm native
   gap cap, exact preserved pins, prefix retention and native-relative step/join
   bounds. It is position-only, not exact global-velocity/C1 closure.
5. Run the same reopened audit on the saved loop. Again await success and verify
   the full matching receipt. The first run on D failed writing that receipt;
   its partial JSON is rejected and retained, not edited into a pass. A copied
   scene must preserve exact candidate/sample hashes and original lineage.
6. Run `sew_idle.py` on the audited loop into **`sewn_v2`**. It keeps the frozen
   approved R11 shared-edge join and all181 native mantle/cape samples. Run
   `../seam_repair_r11/audit_join_strict.py` and `audit_thick_bridge.py` on the saved
   sewn scene. Both must pass, including preservation, topology, aperture closure
   and361 base/thick-seam contact samples. No R12 gate is weakened.
7. Render the **closed R12 baseline** and proposed sewn result with
   `render_sewn_proof.py` into `proof_closed_baseline_v1` and `proof_selected_v1`.
   Same480×480 full-cape camera, atlas lights/material/tint,32 Cycles samples/OIDN.
   These exact, unpainted render bytes form the labelled before/after comparison.
8. Complete181-frame60fps Cycles reviews through
   `../rear_cloth_r10/render_cycles_clean.py`, both `game_rear` and `quarter`,
   into `review_v1/cycles_game_rear` and `review_v1/cycles_quarter`. Copy the sewn
   report beside them. Package and inspect **all ten** unchanged tile pages with
   the same `package_cycles_action.py` and `prepare_contact_pages.py` tools used
   for R12. Source, montage, contact pages and comparison are kept separately.
9. Use `encode_action.py` and `verify_action_transport.py`, then Python
   `check_transport_pixels.py`, keeping fresh `montage_v1`, `contact_pages_v1` and
   `decode_v1` outputs. Inspect complete motion coverage before running this
   folder's `finalize_review.py R13_ROOT VIDEO_FILE`. Its frozen R12 complete
   gates are retained; it adds this correction's baseline, parameters and native
   comparison. Hash-pinned source, previous attack, samples and receipts must
   still match. Publish as **PROPOSED**, without export/install/acceptance claims.

Whole-loop still inspection is not realtime playback or an independent review.
Half-frame intersections do not certify continuous collisions. Thick seam checks
exclude the original fitted mantle and two short outer sidewalls. Universal cloth
self-contact is not proved. Source body-clock error is reported separately from
the sewing pass. Quiet idle softness does not authorize changing the approved
attack cape or the movement-only headwind. Death/greeting/inspection remain open.

Requires external exact model/texture inputs, original native source, Blender4.4,
project art helpers, NumPy/Pillow and the locally supplied preservation helper
listed in `../idle_cloak_r12/REPRODUCE.md`. This is not a standalone fresh-clone
asset package. Repo scripts have `-text` attributes to preserve executed hashes.
