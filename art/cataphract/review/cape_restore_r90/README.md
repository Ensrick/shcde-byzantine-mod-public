# Restore static scale cape and clasp R90

Author2026-10-10 identifies a deformed cape/clasp in the current scale outfit. See INCIDENT.md for the rejected R88/R89 appearance, native source hashes and reproduction. The collapse is inherited from an R68 death-cache opening in R81; previous original-material/mesh preservation checks kept that unrelated action display intact.

This candidate recovers the original draped285-vertex cape from the previously reviewed R77 walking assembly, through the original/current chest frames. All existing faces/UVs and the current deep team-color cloth material remain intact. Fifteen sewn roots are fitted to actual evaluated scale-armor surfaces; a smooth root-row fitting falloff leaves the lower donor drape unchanged before physics. The unchanged32-vertex gold disk is aligned to the right-front shoulder surface and attached at the sewn endpoint. Both attach to spine_03; the old death-track assignment is removed only from this separate static candidate.

Native Blender 4.4 Cloth settles against temporary exterior back/top fields ray-sampled from the actual current armor/mount. These exclude internal overlapping skin/armor layers, preserving the earlier solver's outward contact setup. Initial layout fitting happens before simulation; native output is not pushed out. The flat tailoring key uses the original method: 1.17m length, measured sewn top arc and 1m hem width. Folded positions must not become tiny rest springs. Fifteen pinned vertices, thirty sewn contact exclusions, self-collision and impulse clamps, 0.9kg total mass, 80 structural/60 shear stiffness, original soft bending, 161 frames at 20fps. The curved saddle cantle uses its actual rigid mesh as a separate Blender Collision surface; projecting the steep rim into a height sheet was unstable. No wind/no noise. The final 0.437mm raw step meets the unchanged 8mm settling guard; displayed hanging height is 956mm and pinned error is under 0.0001mm. There are 217 cape/torso surface-pair reports, requiring localized review; all seven other selected surfaces including the tail closure and curved saddle cantle report no pairs. All reported contact triangles are confined to the sewn shoulder fold (z1.937–2.022m), with no contacts below1.9m. The all-visible-mesh check reports only that shoulder fold after the closure correction. Counts are diagnostics, not proof of perfect contact. Raw samples/setup and exact unsuccessful trials remain local in _work. Final native freezes the settled display with Cloth disabled and retains its settings/rest pattern; this is not a rebaked full animation.

Preserved: R88 scale tone, all body/horse/armor/equipment/fist geometry, helmet/plume, rigs/pose, UVs/weights and original materials. Only cape geometry/cache/attachment and clasp attachment/orientation change. Reopened signature checks and actual front/side/rear/context native renders precede author review. Numeric drape extent/contact checks are diagnostics, not appearance approval. Approved production cloth/actions stay separate and untouched.

Reproduce headlessly from repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/cape_restore_r90/probe.py -Tag cat_r90_cape_probe -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/cape_restore_r90/prepare.py -Tag cat_r90_restored_source -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/cape_restore_r90/build.py -Tag cat_r90_direct_cantle_fit -TimeoutSec 600
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/cape_restore_r90/render.py -Tag cat_r90_restored_review -TimeoutSec 600
py -3 art/cataphract/review/cape_restore_r90/compose.py
```

PROPOSED static full-scale-body review. Author approval, full-action rebakes/cloth contact checks, other outfits/appearance combinations, sprites/export/install/game remain open. No desktop/game operation.

## Preserved unsuccessful native trials

The first newly constructed solve used the folded donor drape as its rest shape and enabled self-collision without the source seam exclusions/clamps. Its final raw movement reached199.48mm/frame and displayed height423.39mm, failing the550mm drape gate before save. Exact recipe, setup and raw samples remain under _work/*self_collision_rejected*; log cat_r90_native_drape. The second trial disabled self-collision and extended settling, but was stopped at its exact owned process after source inspection showed the missing flat tailoring key; setup/recipe remain under _work/*Folded_Rest_Rejected* and *folded_rest_rejected*, log cat_r90_native_drape_no_self. No result from either is promoted.

The earlier native_cloak.py implementation explicitly distinguishes the draped starting geometry from its flat pattern, and the approved soft_cloth_r52 setup retains that rest-key dependency. The corrected recipe restores it and its source contact exclusions; it does not relax the drape/settling guards or edit the character to accommodate a broken cape.


The third flat-pattern trial still bunched with separate layered colliders and failed the same guard. Its exact recipe/setup/raw remain under _work/*tailored_layered_rejected*. The fourth trial restores the original exterior-sheet construction from candidates/varangian_torso_r1/native_cloak.py against current scale surfaces. That implementation is a reproducibility dependency, not an independent quality benchmark. Final fifth trial includes the separate upper-tail lamellar closure missed in the first field; zero native cape/closure crossings. The fourth fit and its visible poke-throughs remain preserved in _work/exterior_first_fit.


Final seventh trial keeps the stable rider/mount exterior fields including the tail closure, and adds the actual curved saddle cantle as a separate rigid collider. Native output has no closure/cantle crossings; all-visible native audit reports only the same sewn shoulder-fold contacts. Source/extent/settle/contact/signature guards remain unchanged. Unstable sixth setup/recipe/raw remain under _work/exterior_full_saddle_unstable. Complete incident chronology and local process findings are in INCIDENT.md and PROCESS_REVIEW.md.


Author verdict2026-10-10:3D-APPROVED shown static cape/clasp correction ("Much better, that is fixed"). Exact native/source/quote at author_approval.json. Earlier proposed descriptions remain history; full-action cloth fitting/other appearance combinations/export/game are not accepted by this verdict.
