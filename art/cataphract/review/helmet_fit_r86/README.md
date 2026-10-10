# Original-proportion helmet R86

R85D is REVISE: author2026-10-10 reports a deformed plume and misshapen helmet. Its taper compressed the upper crown to55% vertically versus92% horizontally, and the plume received anisotropic scaling. The complete R85 evidence remains unchanged. See INCIDENT.md and author_feedback.json.

Latest instruction: “Don't worry about clipping, we'll use the helmet as the head.” R86 therefore hides the original CC0_Head_Only object; its mesh remains unchanged and recoverable. It uses the exact original R81 helmet and original cached plume, not the flattened R85 gear. Both pieces receive a single **uniform90% scale plus25mm downward translation**, around world pivot(-0.002,-0.38,2.24). No taper, surface projection, vertex relaxation or separate vertical compression is used. Crown highest point falls by about50mm while retaining the original profile. Every plume shape key receives the same similarity transform, preserving folds and their relative motion.

Both lamellar and full-original-scale body outfits receive identical local helmet/plume meshes. All unrelated mesh/material/object states/rig/fist/pose/body/horse/weapon/shield/cape signatures are protected. Head visibility is the only allowed unrelated-object flag change; original head geometry is verified unchanged.

## Check coverage

build.py pins original source scenes, captures original coordinates, applies the proportional fit and checks shape-key values, world distance/angle preservation, protected scene signatures and identical geometry between outfits. Float32 coordinates use an absolute2-micrometer distance tolerance rather than a relative tolerance on submillimeter vertices. The first overly strict relative-ratio guard rejected a plume sample at2.558e-5 error; its recipe/log remain under _work/build_ratio_tolerance_trial.py and cat_r86_uniform_helmet. No candidate was saved from that attempt.

regression.py reopens **actual saved R85 and R86 scenes**, fits a uniform similarity against source coordinates and evaluates the residual separately for helmet, plume/Basis and all194 plume keys. R85 must fail shape preservation; R86 must pass on both outfits. similarity_regression.json records RED/GREEN results. This is a gear-shape safeguard, not an anatomy or animation quality certificate.

render.py reopens both candidates and checks protected geometry/materials/rig/object states and topology/UV/weights/material indices. It renders close front/side/rear and full-mounted views, then restores exact original gear coordinates and source head visibility in the renderer for matched front/side baselines. The candidate native files remain unchanged. Saved/render/media receipts record sources and hashes. No generated image or paint-over is used; sheets add labels/backgrounds only.

Underlying head crossings are reported but no longer block the author's helmet-as-head route; the head is hidden. Mail/coat contacts remain diagnostics to inspect in actual views, not evidence of a contact-free whole model. Existing source action/cape/cloth approvals remain preserved. Static shape checks do not certify full-motion fits, sprite export, runtime installation, all appearance variants or author acceptance.

## Reproduce

Run from repository root with headless Blender4.4, one owned job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r86/build.py -Tag cat_r86_uniform_helmet_float32 -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r86/regression.py -Tag cat_r86_shape_regression -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r86/render.py -Tag cat_r86_native_review -TimeoutSec 600
py -3 art/cataphract/review/helmet_fit_r86/compose.py
```

The earlier similarity/contact search is preserved in search.py/fit_search.json, but actual head clearance is superseded by the latest instruction. The narrower valid cases there barely changed helmet height; source-contact gates were never justification to squash the crown.

Status: PROPOSED static review. No game launch, desktop control, installation or production action replacement.
