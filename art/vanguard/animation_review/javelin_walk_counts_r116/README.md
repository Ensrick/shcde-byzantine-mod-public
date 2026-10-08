# R116: reduced-count javelin walk

Source: approved R106 walk, `../javelin_carry_r106/manifest_walk.json` and
`approval_walk.json`, SHA-256
`d22348dfe2627d5212cdac20e624e017c48d4bbbad4b64c9f56e5c593945cff3`.
The human-authored Quaternius walk lineage and local full-action adaptation are
retained through R90/R101/R106; no new donor or posing is introduced here.

Hide spare C for two remaining; hide B+C for one remaining. Keep the right-hand
javelin, shield, original fists, all active action curves, attachments, geometry,
UVs, weights, materials and timing unchanged. Each count opens the protected
source afresh and saves a separate scene. Never overwrite an approved input.

Independently reopen the source and both candidates. Compare all original active
curves, action-name inventory, model/material data and exact evaluated display
bone/mesh transforms every eighth-frame through frames 1–81. Check actual visible
javelin count after evaluation. This preserves existing R106 grip/contact limits;
it is not a new anatomical or continuous-collision test.

Render every second source frame, 1–79, from the frozen R106 walk front-quarter
and throwing-arm-side cameras. Use production sprite lighting, 512px Cycles CPU,
six samples. Paired 40-frame previews at 30fps retain the original 60fps source
timing (1.333 seconds, rounded to 1,330ms in GIF). Inspect every phase in both
views before running `record.py`. GIF decoding checks compare timing and pixels.

R115 reduced-count attentive-idle approval is recorded separately from the
author's “Ok next” verdict on commit b3be439f. R116 author review remains pending
until the exact displayed candidate is approved. Sprint, death/count coverage,
66-display-to-70-native migration, eight-facing export, ammo handoff, installation
and game acceptance remain separate work. No game launch or installation here.

Reproduce with headless Blender `build.py`, then `verify.py`, then `render.py`
opened on each count's saved scene and passed `-- 2` or `-- 1`. Use bundled
Python for `compose.py`, inspect all generated contact sheets, then `record.py`.
Build/render/compose refuse to overwrite frozen outputs.
