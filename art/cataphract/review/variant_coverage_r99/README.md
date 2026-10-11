# R99 Cataphract appearance export coverage audit

Read-only inventory completed on 2026-10-11. The exact R77 mounted shield source, all sixteen catalog appearance donors, six current horse-color donors, fourteen historical gear libraries and eleven R96-approved full-scale action sources match their recorded hashes. Post-audit readback also matched. No source scene was saved or changed. This is coverage evidence, not a new model, motion or in-game approval.

## Shield coverage

`current_review_catalog.json` and the actual R77 mounted master agree on sixteen keys. The current master contains the more recent mounted geometry, while `shields/load.py` still selects from the earlier fourteen-entry `catalog.json`. Only seven keys overlap. Matching a name does not establish current silhouette or material equivalence.

| Current shield key | R77 native gear inventoried | Old standalone loader |
|---|---|---|
| `almond_kite/chevrons_white` | Yes | Key exists; current geometry unverified |
| `almond_kite/chevrons_gold` | Yes | Key exists; current geometry unverified |
| `almond_kite/diagonal_white` | Yes | Key exists; current geometry unverified |
| `almond_kite/diagonal_gold` | Yes | Key exists; current geometry unverified |
| `almond_kite/chi_rho_gold` | Yes | Key exists; current geometry unverified |
| `almond_kite/cross_bs_gold` | Yes | Key exists; current geometry unverified |
| `almond_kite/four_discs_gold` | Yes | Key exists; current geometry unverified |
| `almond_kite/crescent_star` | Yes | Missing |
| `almond_kite/flower_border` | Yes | Missing |
| `sentinel_round/chi_rho` | Yes | Missing |
| `sentinel_round/flower_border` | Yes | Missing |
| `sentinel_round/crescent_star` | Yes | Missing |
| `sentinel_round/tetragrammatic_cross` | Yes | Missing |
| `sentinel_round/four_discs_cross` | Yes | Missing |
| `sentinel_round/scalloped_star` | Yes | Missing |
| `sentinel_round/diamond_ring` | Yes | Missing |

The nine missing keys exist in the current mounted source; they are not missing art. They need current gear-only packaging and explicit export routing. Preserve the historical long-kite libraries as historical evidence. The inspected current master contains teardrop and small-round shields, not a separate triangular family. A hidden legacy carrier is not proof of triangular coverage or approval.

The actual large Hoplite shield is excluded. Its accepted motifs on Cataphract shapes remain allowed. Blank and scalloped-star teardrops are excluded; the small-round scalloped star remains included. Consult `shields/VARIANT_RULES.md` and the author history before changing this set.

## Horse appearances

| Coat | Current art donor | Existing runtime pool |
|---|---|---|
| Bay | R41 | Yes |
| Black | R43 darker Black | Yes |
| IronGrey | R41 | Yes |
| Chestnut | R41 | Yes |
| Palomino | R41 | No; separate integration decision |
| White | R41 | No; separate integration decision |

Use R43 for Black, not the older R41 Black preview. Transfer only the current horse material branches and texture/semantic attribute bindings onto the exact approved action actor. Never replace its rider or rig with an appearance donor. Six art donors do not expand the four-coat runtime pool automatically. The documented four-coat × two-weapon × seven-rarity distribution remains 56 combinations with eight gold cards. A six-coat pool would be 84 with twelve gold, requiring a separate integration decision.

## Safe continuation checklist

1. Freeze the chosen approved action, current appearance sources and recipes by hash. R97 rest fitting remains proposed; do not add it to the approved action manifest without author review.
2. Package only shield geometry/material/texture data from the current source in its stable carrier coordinate system. Exclude obsolete rider bones, death release actions and hidden duplicate carrier geometry. Verify an actual append into a disposable current actor, not just the library directory.
3. Preserve UVs, textured team surfaces, transparent fixed artwork and native mask nodes. The receipt records material flags and node names only; it does not prove that every style produces a correct mask. Use the appropriate keyed-shader/alpha-preserving mask path and inspect red/blue/green renders. Do not interpret a missing generic team flag as proof a keyed texture has no team color.
4. Check visible shield meshes and body/equipment contacts over each complete action. Historical R77 intersection tests are not continuous-clearance or positive grip proof. Apply the current R81 shield-arm fit; never transfer the older actor from R77.
5. Export facing turns from native evaluated-mesh snapshots. Keep R98's 32-frame gait/128-frame secondary-motion loop distinction; do not truncate cape/plume motion to fit a short bank without a separately reviewed solution.
6. Keep armor kind, shield, horse, weapon and gold rarity axes explicit. The R96 runtime audit found no scale-armor or shield selection axis; check current implementation separately before routing any bank. Maintain the author's remaining-pool rule and distinguish art acceptance, export readiness, installation and game acceptance.

## Evidence and reproduction

- `audit_receipt.json`: actual native frame-zero object/mesh/UV/material inventory, carrier-local bounds and hashes, all donor/library/action file integrity.
- `verification.json`: repeat readback of referenced hashes and scope counts.
- `audit.py` / `run.ps1`: headless read-only audit with two Blender threads, two owned CPU cores, BelowNormal priority and a ten-minute timeout. Runner refuses existing logs and the audit refuses overwriting its receipt; use a fresh isolated output directory for a new run.
- `_work/audit.log`, `_work/audit.err`, `_work/job.json`: completed owned job, exit zero.
- `INCIDENT.md`: preserved discovery/read failures and their scope.

No render was produced for this inventory, and none is claimed as visually reviewed. There was no asset repair, runtime/dependency change, game launch, installation or desktop use. Shield packaging, complete variant export/contact/mask checks, walk-loop routing and author/game acceptance remain open.
