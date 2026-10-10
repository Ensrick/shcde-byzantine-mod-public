# R78: retained shields on the approved canter

**3D-APPROVED shown kite canter, 2026-10-09: author “Great! Next”.** No sprites, runtime, installation or game testing.

Sixteen retained R72 shield appearances are attached to the existing carrier of the exact approved R64 canter. The rider and horse motion, armor, cape and plume tracks, original fists, meshes, UVs, weights, shape keys, material values and native control bounds are preserved. Only the original round shield render parts are hidden. No body animation or cloth solve is replaced. The release-only shield ground fit from R72 is not applied to this mounted action.

## Review media

- `kite_game.gif` / `kite_game.mp4`: complete front-quarter loop.
- `kite_right.mp4`: complete side loop, showing the shield attachment and cape.
- `kite_opposite.mp4`: complete rear-quarter loop.
- `shield_comparison.jpg`: round and kite shields at seven matched phases.

The original 128-frame, 40 fps action lasts 3.2 seconds. Each review movie shows 64 original samples at 20 fps over that complete period. Three fixed cameras fit the full loop. The GIF is 320px; movies are 480px. Composition adds only a background, labels, scaling and codec conversion.

## Evidence and limits

`scene_receipt.json` pins the candidate and its two sources. `saved_checks.json` reports 257 integer/half phases and 4,112 shield poses: no reported surface crossings, and zero drift in protected rig, weapon, cape and plume tracks. Original base mesh/topology, UV, weight, shape-key coordinate and material hashes are preserved through save/reopen. Actual imported shield geometry is also checked against the original master.

The native control bounds are unchanged. The canter check excludes only the rest-style heuristic `rest elbow too high`; this is not universal anatomical certification. Grip straps intentionally contact the hand. Finite triangle-surface sampling does not prove containment or continuous clearance.

All 192 decoded movie frames were inspected in nine temporal sheets, plus the seven round-shield comparison phases and the full-size native frames listed in `self_review.json`. The larger white-chevron kite follows the carrier without obvious new shield penetration or geometry loss in those views. This is a single-agent visual audit, not real-time playback or author approval of every design in motion.

**Inherited R64 limitations remain:** fractional rear/leg contacts at 4.5/6.5 and fitted-shell flags are recorded in the original approval/README. This shield-only review does not fix them or certify continuously collision-free horse armor. An interpolated export must address that separate limitation. Only the shown steel/mace/Black assembly has this complete visual review; lance, other coats, gold armor, remaining actions and game integration remain open.

## Reproduce offline

Run `reproduce.ps1` from the repository root. It runs build/check/render as one hidden Blender job at a time, then compose/decode. Requires Blender 4.4, Pillow, NumPy and imageio-ffmpeg, the hash-pinned original source scenes, and the adapter dependencies in `case.json`. These stages were run separately here; the wrapper itself is not a claimed fresh end-to-end repeat. Preserve sealed receipts/media before rerunning because outputs are reused.

For early review assembly, invoke `compose.py --view NAME` only after all 64 native PNGs exist. The first side assembly invocation had 61 and correctly failed its completeness gate before writing a movie. `assembly_early_attempt.json` preserves the evidence and the subsequent successful 64-frame recheck. No model change or gate weakening was used to recover.

The exact verdict and displayed media hashes are recorded in `author_approval.json`. Approval does not widen the check coverage or resolve inherited source limitations.
