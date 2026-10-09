# Byzantine spathion, revised candidate R2

This is a **3D review candidate**, not a replacement in a unit atlas or the game. It is a shared, headless-Blender-built sword and fitted scabbard for the Vanguard and Icon Bearer. The two photographed configurations in the author's 2026-10-08 Downloads are design references, not source textures. The resulting geometry and materials are original to this mod.

## Shape and historical basis

- Straight, double-edged one-hand spathion with a moderately broad blade and a rounded acute point. Overall length is 1.022 m including the hilt; exposed blade is 0.780 m long and 0.054 m wide at the base. Each face has a mirrored continuous bevel from edge to centre ridge, without the former flat central strip.
- The short **straight** cruciform guard is a 12th-century-informed adaptation. The modern replica photos show an earlier-looking long cast blade sleeve; this candidate uses only a narrow, flat 15 mm brass blade cuff rather than a large gold block.
- A flattened, wood-core-shaped, wine-brown leather scabbard has a small brass mouth cuff/locket, two suspension mounts, and a chape. The decorative S appliques were removed at the author's request.
- Low-poly, faceted hand-finished surfaces are intentional at 2.5D sprite scale. No full-body animation, grip contact, or hip collision is implied by this standalone review.

Background: Aleksić, [*Some Typological Features of Byzantine Spatha*](https://doiserbia.nb.rs/ft.aspx?id=0584-98881047121A) describes the straight double-edged type and its long use; Oța, [*Middle Byzantine period weapons*](https://www.persee.fr/doc/mcarh_1220-5222_2020_num_16_1_2137) describes an earlier Byzantine hilt/scabbard context. The author-provided photos are of a modern Living History Market reproduction and are not dated archaeological evidence by themselves.

## Rebuild and attach

From the repository root, run headlessly:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -b --python art/shared_gear/spathion_r1/build_spathion.py
```

Outputs: `byzantine_spathion_r1.blend`, `dimensions.json`, and `review/*.png`. The builder is the editable source; rerunning it deterministically recreates the scene. Each root empty defines the grip origin, with +Z toward the tip and +Y toward the cutting edge. The root's scene translation separates the two variants for review; meshes remain local to their respective root. Do not bone-parent the blade by its tip or a world-space offset. At integration, bind `SPATHION_DRAWN__grip_origin` to the verified palm sword-grip frame, and bind `SPATHION_SHEATHED__mouth_grip_origin` to the verified left-hip scabbard frame; fit both against the actual current unit pose and complete actions.

The current Icon Bearer builder creates `IB_Spathion` and `IB_Scabbard` in `art/icon_bearer/ib_common.py`. The current Vanguard carries `Vanguard_Sword` and `Vanguard_Death_Sword`; its sheath assembly is in `art/vanguard/gear/scabbard.py`. These are **integration targets**, not files modified by this candidate. Preserve their current weapon grips, drawing/sheathing events, death props, and other active edits. After author approval, use an isolated adapter and render each unit's front, side, back, and three-quarter 3D views plus grip and hip close-ups before any sprite export.

Review status: **R2 unapproved 3D candidate**. R1 remains in Git history at commit `a17aa062`; R2 changes only the blade bevel, guard, cuffs and scabbard decoration. No unit source, atlas, runtime, or game installation was changed.
