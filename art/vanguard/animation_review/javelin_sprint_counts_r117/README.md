# R117: reduced-count javelin sprint

Source: approved R106 sprint, `../javelin_carry_r106/manifest_sprint.json` and
`approval_sprint.json`, SHA-256
`203a4b12a77af7530d85fb755c2d10695ffc48d2f72675fecf110c01327c2540`.
The human-authored Quaternius sprint lineage and local full-action adaptation are
retained through R92/R102/R106; no new donor or posing is introduced here.

Hide spare C for two remaining; hide B+C for one remaining. Keep the right-hand
javelin, shield, original fists, all active action curves, attachments, geometry,
UVs, weights, materials and timing unchanged. Each count opens the protected
source afresh and saves a separate scene. Never overwrite an approved input.

Independently reopen the source and both candidates. Compare all original active
curves, action-name inventory, model/material data and exact evaluated display
bone/mesh transforms every eighth-frame through frames 1–41. Check actual visible
javelin count after evaluation. This preserves existing R106 grip/contact limits;
it is not a new anatomical or continuous-collision test.

Render every second source frame, 1–39, from the frozen R106 sprint front-quarter
and throwing-arm-side cameras. Use production sprite lighting, 512px Cycles CPU,
six samples. Paired 20-frame previews at 30fps retain the original 60fps source
timing (0.667 seconds, rounded to 670ms in GIF). Inspect every phase in both
views before running `record.py`. GIF decoding checks compare timing and pixels.

R116 reduced-count walk approval is recorded separately from the
author's “Good, next?” verdict on commit 479a305d. R117 author review remains pending
until the exact displayed candidate is approved. Death/count coverage,
66-display-to-70-native migration, eight-facing export, ammo handoff, installation
and game acceptance remain separate work. No game launch or installation here.

Reproduce with headless Blender `build.py`, then `verify.py`, then `render.py`
opened on each count's saved scene and passed `-- 2` or `-- 1`. Use bundled
Python for `compose.py`, inspect all generated contact sheets, then `record.py`.
Build/render/compose refuse to overwrite frozen outputs.
