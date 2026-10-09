# Reproduce the Lord death-cloak review

**Historical static-fit route; rejected.** Use [CURRENT_PIPELINE.md](CURRENT_PIPELINE.md)
for the one-piece physical garment. The older steps below remain reproducible
failure evidence and must not be used to finalize a passed review.

Run headless Blender4.4 through `art/lord/animation_review/run_review.ps1`,
two threads per job, hidden, fresh output folders and unique log tags. Check free
space first with `../idle_cloak_r13/preflight_space.py`. Outputs are retained
at `C:/CodexArtBackups/lord-varangian/death_cloak_r14`; original D sources are
read-only. No game, desktop, source cleanup or other sessions' files.

1. Verify the original approved death SHA in REVIEW.md and inspect the actual
   scene, including active visibility and mesh shape actions. The source's
   old visible R2 shoulder-wrap cloth drifts independently of the torso. The
   source's hidden Broad fitted mantle is torso-driven. Do not attach another
   cloak to a rejected old cloth bake or unhide a duplicate without recording
   that cloak-display change explicitly. These layers are not the body rig.
2. Run `native_fitted_margin.py` on the original scene into `native_v11`. It
   reuses the hash-frozen native recipe, original body clock and fixed flat rest,
   two-second preroll and complete0–162/30fps action on a60Hz solve. It hides
   only the failed old R2 cloak layer and uses the original fitted Broad layer.
   Preserve the source data/actions; only their cloak display changes. It uses
   the documented collar cut, private floor/mace/mantle collisions and higher
   solver quality. Keep setup/effective recipe/raw archive/replay separately.
3. Await successful exit. Run `../audit_return_cloth_r10.py` and `audit_floor.py`
   on the saved native replay; run `../rear_cloth_r10/measure_reference_native.py`
   for raw fabric diagnostics. Refuse any contact or preservation failure,
   including source-visible equipment. Do not mistake a running job, sparse
   progress line or a written failure receipt for a passed prerequisite.
4. Straight `sew_death.py`/`sewn_v1` and curved `sewn_v2` are retained failures.
   Run `sew_fitted_death.py` only on the completed, audited replay into `sewn_v3`.
   The active mantle is taken from the native report; the34-vertex rear boundary
   must match the recorded original topology profile. It preserves original
   assets/body/native cape and adds the existing65-triangle seam with a fixed
   tapered30mm left-shoulder allowance only on50 copied mantle vertices. Run
   `audit_seam.py`, `audit_thick_seam.py`, `audit_floor.py` and `audit_mantle_fit.py`
   on the saved join. Original/unaffected mantle regions have separate limits.
   All649 half-native/quarter-original samples and original asset/body checks
   remain mandatory. Original fitted mantle and short seam sidewalls have the
   separately stated coverage limits; no universal or continuous collision claim.
5. Render diagnostic five-pose views with `render_phases.py` and inspect them.
   These are clearly labelled diagnostic images, not a complete action review.
   Render the complete325 frames with `run_full_render.ps1`, views `game_rear`
   and `quarter`, into `review_v3/cycles_game_rear` and `cycles_quarter`. It runs
   `render_action.py` headlessly at two threads with a30-minute hard bound per
   view (the ordinary launcher retains its15-minute bound for short stages).
   These are offline reviews, not foreground Blender instances. Copy the
   sewn report into `review_v3/report.json`; no scene save or source pixel edits.
6. Python `package_action.py REVIEW_DIR MONTAGE_DIR`, then the existing
   `../rear_cloth_r10/prepare_contact_pages.py MONTAGE_DIR/overview CONTACT_DIR`.
   Use `montage_v3`, `contact_pages_v3` and `decode_v3` for the selected candidate.
   Inspect all17 contact pages and close-up phases. The renderer uses actual
   atlas Cycles lighting, team tint and materials with16 samples/OIDN. Reduced
   review resolution is not sprite export or author acceptance.
7. Blender `encode_action.py MONTAGE_DIR/overview VIDEO_FILE`, then
   `verify_transport.py VIDEO_FILE DECODE_DIR`; Python
   `../rear_cloth_r10/check_transport_pixels.py DECODE_DIR`. Preserve all325
   rendered samples,60fps and first/middle/final transport checks. No invented
   or interpolated video frames. Run `finalize_review.py ROOT VIDEO_FILE` only
   after full authoring-agent still inspection and all receipts pass.
8. Commit own recipe/evidence paths; update only owned Lord ledger rows. Keep
   the result PROPOSED until the author reviews the complete two-angle movie.
   No sprites, runtime wiring, deployment or whole-unit completion in this pass.

These inputs require the external exact Lord source, its textures, installed
Blender/NumPy/Pillow and the existing locally supplied preservation helper.
This is not a self-contained fresh-clone model package. Failed native trials,
refused adapters, raw samples and exact logs remain outside Git with the review
history; see REVIEW.md. The source assumptions are action-specific. R13 idle
and prior approved attacks must not be regenerated from these death settings.
