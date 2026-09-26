# Hoplite 90% scale review candidate

The author judged the in-game Hoplite about 10% too large. This candidate changes only
`px_per_m` from 57.37 to 51.633 (exactly 90%) on the same 384 px canvas, 64 px/unit atlas,
ground pivot, camera, lighting, model, actions, and materials. It is **not installed** and
does not replace the approved B3 sprite files. The image is a native-pixel comparison of
idle, walk, and thrust in front and side facings; its two rows were not resized for display.

`sprite_config.json` is a copy of the current renderer config with the single numeric
scale change and an explanatory note. `make_review.py` assembles the current B3 finished
frames and the candidate's finished frames. The action hashes and base `.blend` hash
match the current B3 render. The B1 helper hash changed since B3 was first exported, but
the sampled poses have the same silhouette; this candidate must still be reviewed with
the other pending animation fixes before a full export.

To reproduce from the repository root, run headless Blender 4.4 with
`art/hoplite/sprites/render_sprites.py -- --config art/hoplite/sprites/candidates/scale_90/sprite_config.json --out art/hoplite/sprites/candidates/scale_90/out/raw --lighting-test --test-presets hoplite-b`, then `finish_sprites.py --raw art/hoplite/sprites/candidates/scale_90/out/raw --out art/hoplite/sprites/candidates/scale_90/out/frames --groups lighting/hoplite-b`, then `make_review.py`. The generated `out/` is local and ignored.

Validation: all 24 sampled frames rendered; the finisher reported zero canvas-edge clips.
The author's in-game size judgment is still required before promoting this scale to every
sprite state.
