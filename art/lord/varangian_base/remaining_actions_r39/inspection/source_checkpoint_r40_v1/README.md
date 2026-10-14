# Lord R40 inspection source checkpoint

This archive preserves **87 exact repo-local text sources**, including the final
cloth/media dependency closure and the owned arm-gold, failed cloth, short trial
and observer recipes. Payloads total 647,180 bytes; 29 originals use CRLF. Models,
textures, arrays, pictures, movies, executables and local path bindings remain
outside Git. The actual original sources were never rewritten.

The final source is the reviewed two-hand slow inspection with the arm-scale
shader correction and a fresh quiet-standing cape solve. The corrected case is
`inspection_bend012_r40`: 406 genuine native samples, 120 settling frames and all
286 action poses. The saved audit completed 571 raw replay samples and 286 full
shell/body/self phases with zero measured crossings. The action is 4.75 seconds
at 60 Hz. Those scoped checks do not certify continuous or half-frame body
contacts, cloth naturalness, appearance, sprite timing, export or author approval.

`SOURCE_CHECKPOINT.json` binds the actual final source, physics and three media
freezes. Each media bank requests all 144 unique phases and 173 output frames at
30 Hz, including the declared 30-frame endpoint hold. Cameras, EEVEE32 lights,
team-tint settings and framing match the accepted capeless review; materials
come from the corrected arm-gold and caped source. Media
completion and author review are separate from this source-byte checkpoint.

## Run the bound media

Run from the repository root with the owner's configured Python/runtime. Existing
banks are immutable; preparation refuses to overwrite them. Input locators below
come from trusted private bindings, and their hashes must match the checkpoint.

```text
python -B art/lord/varangian_base/remaining_actions_r39/inspection/caped_media_r40/prepare_bank.py --build <G73-RESULTS.json> --build-sha256 75462d48cee5ac324e2a8a91311b1cf24ae2584b20c3a59ede3b4c23cb9ec6d3 --audit <G74-RESULTS.json> --audit-sha256 8341f47a39df13aa2c12ab3387a625ed148c459b3e610cab6cb8a815bc5bd20a --solve-freeze <G73-SOLVE_FREEZE.json> --solve-freeze-sha256 a06852edc18a4d30a879624eed4153973e244cc87a74ef776b97041d26112b4d --material-proof <MATERIAL_PATCH_PROOF.json> --material-proof-sha256 a295091fb3585c34644fef52fe247e23749b559d230a7095b865f21adea77940
python -B art/lord/varangian_base/remaining_actions_r39/inspection/caped_media_r40/run_capture.py --bank caped_scan_front_quarter_v1 --expected-freeze-sha256 59d61203f010c6d7bbcf81a939fd9a8b513eb9955d695e0b2016f744ddb6d6e7 --resource-grant <root-exclusive-grant>
python -B art/lord/varangian_base/remaining_actions_r39/inspection/caped_media_r40/package_capture.py --bank caped_scan_front_quarter_v1
python -B art/lord/varangian_base/remaining_actions_r39/inspection/caped_media_r40/package_overview.py
```

Capture rear and side sequentially with bank names `caped_scan_rear_quarter_v1`
and `caped_scan_right_side_v1`; their exact freezes are in the checkpoint. Only
the root owner grants native jobs. The original 600-second child bound, two CPU
threads, BelowNormal priority and RAM floors remain enforced. Package each view
only after its actual clean owned completion; build the overview only after all
three complete. Never reinterpret a failed wrapper or unknown native exit as
zero. [Terminal-race evidence and tested fix](../head_motion_review/terminal_grace/README.md)
and [original shader stamp failure](../arm_gold_r40/FAILED_STAMP_API_R1.md) remain
separate. The rejected self-crossing first cape and short diagnostic recipes are
preserved as source snapshots, without promoting their outputs.

## Exact byte recovery and Git verification

The established reversible format uses `__R39_BIND_*__` root markers in `.snap`
copies; the prefix identifies the format, not a different source model. The
manifest records original/sanitized hashes, byte counts, required markers and
exact CRLF line indices. Scoped `.gitattributes` prevents Git conversion of the
archive itself. Restored copies retain their transport names and never overwrite
or automatically reintegrate original files.

```text
python -B restore.py --bindings <trusted-private-LOCAL_BINDINGS.json> --verify-only
python -B restore.py --bindings <trusted-private-LOCAL_BINDINGS.json> --out <fresh-private-directory>
python -B test_restore.py --bindings <trusted-private-LOCAL_BINDINGS.json> --work <fresh-test-directory> --receipt <fresh-private-test-receipt.json>
python -B verify_staged.py --repo <repository-root> --receipt <fresh-private-staged-receipt.json>
```

Run the first three commands inside this checkpoint directory. `RECOVERY_TEST.json`
records 87/87 exact original-byte restorations, 76 Python syntax checks and three
successful refusal cases: a changed **used** binding, a corrupted snapshot and an
occupied output directory. Stage only owned paths, then run `verify_staged.py`;
it compares every staged archive Git blob with the exact working bytes and checks
all original source hashes without writing to Git. Native assets and all private
source/receipt locators are required separately for a later rerun.
