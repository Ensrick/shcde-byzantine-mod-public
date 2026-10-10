# R79: retained shields on the approved two-blow mace attack

**3D-APPROVED shown two-overhand-blow kite attack, 2026-10-09.** See `author_approval.json`. Additional shield-preview rounds skipped at author direction; see `SHIELD_REVIEW_SCOPE_2026-10-09.md`. No sprites, runtime, installation or game testing.

The 16 retained R72 shield appearances are appended to the original carrier of the exact approved R58 two-overhand-blow mace attack. The rider, horse, shield and weapon tracks, native bounds, original fists, armor, materials, cape and plume remain unchanged. The accepted source is a preservation checkpoint; this is not evidence of a general automatic animation method. Its original 72-frame, 40 fps action lasts 1.8 seconds, including both blows and recovery.

## Bounded rein adjustment

Direct mounting failed the actual native contact gate: all nine kite designs crossed the loose reins at 40 of 145 sampled phases. Seven round designs passed. `failed_direct_mount/` preserves the original helpers, frozen scene/check receipts and settled logs; the original failed native scene remains in ignored `_work/`. See `INCIDENT.md` for the source hashes, pipeline audit, RED result and acceptance matrix.

Only the shield-side loose rein middle span changes. A smooth sine-squared taper moves it closer to the horse, at most 130mm in rest geometry (-120mm sideways, -50mm forward). Four rings at each attachment and the entire opposite strip stay unchanged. The original native horse surface binding is renewed at the source rest pose. This is a declared geometry fit, not a new rein physics simulation or a rider pose correction. Shield size, rigid local geometry, grip station, cloth tracks and the other original assets are preserved. The R72 release-only shield ground fit is not used.

## Evidence and review scope

`scene_receipt.json` pins both source scenes and the final candidate. `saved_checks.json` reports 145 integer/half phases, 2,320 shield poses and zero reported shield-surface crossings. The additional actual rein/body/horse/armor/cape/plume/weapon test also reports no forbidden crossings. Bridle and pommel are intentional inherited rein endpoint mounts, excluded only from that additional test; the shield test keeps the same equipped targets as the failed baseline.

Reopened rein endpoints and the opposite rein have zero coordinate drift against the source. Both complete rig poses, original shield/weapon matrices and cape/plume coordinates also have zero sampled drift. All original base-mesh/topology/UV/weight/shape-key hashes except the declared rein match, and all original material values match. The rein is changed by a coordinate-only operation; its resulting full mesh hash is pinned separately. Imported shield topology and carrier-local rigidity are checked through the action. Original native control bounds remain; only the rest-style heuristic `rest elbow too high` is excluded, not an attack joint limit.

Three full kite views were rendered at fixed cameras, then all 108 decoded frames inspected in six temporal sheets. Seven matched round-shield phases and the full-size views listed in `self_review.json` were also inspected. This is a single-agent temporal visual audit, not real-time interactive playback or author approval of every design.

- `kite_game.gif` / `kite_game.mp4`: complete front-quarter attack.
- `kite_right.mp4`: complete side attack, attachment and cape.
- `kite_opposite.mp4`: complete rear-quarter attack.
- `shield_comparison.jpg`: round and kite at seven matched phases.

Each movie has 36 original samples at 20 fps over the full 1.8-second action. Movies are 480px; GIFs are 320px. Composition adds only a background, labels, scaling and codec conversion.

## Limits and next work

Finite triangle-surface checks do not prove containment or continuous clearance. The original R58 cape is an explicitly fitted PBD loop with up to 25.3207mm seam closure; original resting plume contacts remain recorded. No new cloth solve or body motion is claimed. Only the shown steel/mace/Black kite assembly has this full visual review. R66 forward lance and R67 downward lance attacks are already approved in their shown assemblies. Further uppercut/lance shield-preview rounds are skipped at author direction. Other combinations, inter-action appearance consistency, sprite export and current game acceptance are not certified by this review. Reconcile the declared action-specific rein route before final assembly/export rather than silently replacing an approved source.

## Reproduce offline

Run `reproduce.ps1` from the repository root. It executes build/check/render as one hidden Blender 4.4 job at a time, then composition/decode. Python needs Pillow, NumPy and imageio-ffmpeg. Source paths/hashes and adapter dependencies are in `case.json`. Stages were actually exercised separately; the wrapper itself is not a claimed fresh end-to-end repeat. Preserve sealed receipts/media before rerunning because output names are reused.

For early assembly, invoke `compose.py --view NAME` only after all 36 native images for that view exist. The complete render count is 115: three loops plus seven round comparison frames.
