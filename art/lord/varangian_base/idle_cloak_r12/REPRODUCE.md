# Idle cloak R12 replay recipe

Use headless Blender4.4 through `art/lord/animation_review/run_review.ps1`.
Every output directory and log tag must be fresh. The scripts reject reuse.
Do not overwrite the approved model or the R11 third attack.

The source is the external `cloaked_r9/Lord_Alert_Idle.blend` whose SHA256 is
`2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7`.
Resolve the local backup location before executing; folder names alone are not
source authority. The preserved source action is
`Varangian_Danish_Alert_Idle_R1`,0–90 at30fps. No retargeting or new posing.

1. `inspect_idle.py` inventories the original. `native_idle.py` runs the frozen
   native recipe with three warmup loops,60Hz, air damping3, gravity and **no
   wind/noise**. Its output includes raw samples and a separate editable setup.
   The wrapper/effective/frozen recipe hashes are in its `report.json`.
2. Run `rear_cloth_r10/audit_return_cloth_r10.py` on the native display scene.
   It reopens both scenes, checks protected original assets/actions/rig and
   body/weapon geometry, and tests the actual thick cape at361 half frames.
   All displayed contacts must be clear. `native_fabric_audit.json` retains
   stretch and step diagnostics; it is not visual approval.
3. Run `close_position_loop.py` on that audited scene into a new folder, then
   run the same saved-scene audit again. This is an explicitly derived,
   position-only endpoint closure, not exact global velocity/C1 closure.
   See `LOOP_REVIEW.md` for the rejected attack helper, diagnosis and bounds.
   The native archive remains untouched. All pins/body motion stay unchanged.
4. Run `sew_idle.py` on the audited derived scene into a new folder. It applies
   the frozen R11 shared-edge construction:65 triangles join the native cape
   to the original shoulder mantle without changing their sample positions.
   The reference builder's hash is verified before execution.
5. Reopen the sewn scene and run `seam_repair_r11/audit_join_strict.py` and
   `audit_thick_bridge.py`. Require protected assets/actions/body unchanged
   relative to the parent;361 contact samples clear; shared-edge continuity,
   winding and manifold checks clear; all reproduced aperture rays closed.
   Do not hard-code the previous attack's82-ray count for this idle.
6. Render the sewn scene with `seam_repair_r11/render_proof.py` into a fresh
   proof folder. Render complete181-frame views with
   `rear_cloth_r10/render_cycles_clean.py`, one `game_rear` and one `quarter`,
   each in its own output directory. Those view/output pairs are supplied as
   the launcher's `-Mode` string. Actual atlas lights/materials/team tint are
   used:16 Cycles samples, OIDN,240×320,60fps. No saved scene changes.
7. Copy the sewn `report.json` beside the two `cycles_*` folders. Use Python
   `rear_cloth_r10/package_cycles_action.py REVIEW_FOLDER MONTAGE_FOLDER`, then
   `prepare_contact_pages.py MONTAGE_FOLDER/overview CONTACT_PAGES_FOLDER`.
   Inspect **all ten pages** and rear close-ups. This is still-sequence
   inspection, not realtime playback, an independent reviewer or acceptance.
8. Use Blender `rear_cloth_r10/encode_action.py` with the montage overview and
   a fresh MP4 path, then `verify_action_transport.py` with that MP4 and a
   fresh decode directory. Python `check_transport_pixels.py DECODE_DIRECTORY`
   must pass. These steps transport actual rendered frames, not AI imagery.
9. After inspection, `finalize_review.py BACKUP_ROOT VIDEO_FILE` records the
   current folder layout, hashes, separate native/derived evidence and the
   proposed review. Other output names require a separate documented recipe.
   User review is still required before this action is accepted/exported.

Do not confuse the comparisons: the60Hz copied body clock differs by about
1.377µm from the original floating evaluation; sewing changes it by exactly0
relative to its parent. Neither comparison licenses changing the stance.

Dependencies: original external source and textures, Blender4.4, NumPy,
project art tools and Pillow for layouts. The preservation helper used locally
is `art/reference_workflow/checks/compare_preservation.py`, SHA256
`623a86390b87fd41f494dd30ae9d4d33b37140a0ccf4247e47e0361ccaf7f3eb`.
That helper was supplied by another session and is untracked; its exact copy
is retained with the earlier R11 external evidence. This folder is a scoped
recipe/evidence record, **not a self-contained fresh-clone asset package**.

Limits: half-frame contact sampling is not continuous collision certification.
The new thick-bridge test excludes the unchanged fitted mantle, universal
garment self-contact and two short outer sidewalls. Atlas export, installation,
death cloth and other actions remain separate. Source backups are the rollback.
