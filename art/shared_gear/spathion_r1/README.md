# Byzantine spathion, revised candidate R11

This is a **3D review candidate**, not a replacement in a unit atlas or the game. It is a shared, headless-Blender-built sword and fitted scabbard for the Vanguard and Icon Bearer. The two photographed configurations in the author's 2026-10-08 Downloads are design references, not source textures. The resulting geometry and materials are original to this mod.

## Shape and historical basis

- Straight, double-edged one-hand spathion with a **subtle** triangular taper from a 60 mm base to 47 mm where the terminal curve begins, followed by a 115 mm convex finish to a sharp tip. The photographed replica appears slightly blunt; the candidate follows the author's preference for a sharp point. Overall length is 1.034 m including the hilt; exposed blade is 0.780 m long. Both faces have mirrored continuous bevels from edge to centre ridge.
- The short **straight** cruciform guard is a 12th-century-informed adaptation, now thinner and more cast-looking with stepped finials. The modern replica photos show an earlier-looking long cast blade sleeve; this candidate uses a rounded 25 mm brass cuff on the sword that fits over the sheath mouth.
- The reddish wooden grip and riveted metal pommel are **one continuous mesh**. The wood swells gently through the palm, reaches a slightly greater width than the pommel, and continues at nearly full width into the guard with only a short brass junction. The brass pommel is softly squared in cross-section, broadest at its rounded terminal end, and narrows up its riveted sleeve toward the grip. The cross-section transitions continuously from rounded rectangle to oval through the wood; the terminal lip and shallow groove remain smooth rather than hard-edged.
- A flattened, wood-core-shaped, wine-brown leather scabbard follows the blade's taper and has two suspension mounts and a chape. Its metal mouth cap was removed: the **sword's own rounded brass base cuff** is wider than both blade and sheath mouth, and seats over the opening like a lid. The decorative S appliques remain removed.
- The blade uses a cooler, darker blue-grey steel tone between the current Icon Bearer's neutral sword steel and the Cataphract's armor, with a smoother polished finish. The fittings use a paler, less orange gold with lower roughness so their metal highlights read more clearly. These are candidate material values under the review lights, not verified in the game renderer.
- Low-poly, faceted hand-finished surfaces are intentional at 2.5D sprite scale. No full-body animation, grip contact, or hip collision is implied by this standalone review.

Background: Aleksić, [*Some Typological Features of Byzantine Spatha*](https://doiserbia.nb.rs/ft.aspx?id=0584-98881047121A) describes the straight double-edged type and its long use; Oța, [*Middle Byzantine period weapons*](https://www.persee.fr/doc/mcarh_1220-5222_2020_num_16_1_2137) describes an earlier Byzantine hilt/scabbard context. The author-provided photos are of a modern Living History Market reproduction and are not dated archaeological evidence by themselves.

## Rebuild and attach

From the repository root, run headlessly:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -b --python art/shared_gear/spathion_r1/build_spathion.py
```

Outputs: `byzantine_spathion_r1.blend`, `dimensions.json`, and `review/*.png`. The builder is the editable source; rerunning it deterministically recreates the scene. Each root empty defines the grip origin, with +Z toward the tip and +Y toward the cutting edge. The root's scene translation separates the two variants for review; meshes remain local to their respective root. Do not bone-parent the blade by its tip or a world-space offset. At integration, bind `SPATHION_DRAWN__grip_origin` to the verified palm sword-grip frame, and bind `SPATHION_SHEATHED__mouth_grip_origin` to the verified left-hip scabbard frame; fit both against the actual current unit pose and complete actions.

The current Icon Bearer builder creates `IB_Spathion` and `IB_Scabbard` in `art/icon_bearer/ib_common.py`. The current Vanguard carries `Vanguard_Sword` and `Vanguard_Death_Sword`; its sheath assembly is in `art/vanguard/gear/scabbard.py`. These are **integration targets**, not files modified by this candidate. Preserve their current weapon grips, drawing/sheathing events, death props, and other active edits. After author approval, use an isolated adapter and render each unit's front, side, back, and three-quarter 3D views plus grip and hip close-ups before any sprite export.

Review status: **R11 shape accepted by the author for 3D unit fitting** (“Good enough,” 2026-10-09). Fitted-unit, action, sprite, and in-game review remain open; see [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md). R1 remains in Git history at commit `a17aa062`; R2 at `6e8a8d34`; R3 at `188eaa61`; R4 at `6dd82f2b`; R5 at `3b9e2f72`; R6 at `7f2ab773`; R8 at `9465daf0`; R9 at `4e910379`; R10 at `285302f2`; R11 at `99b76d2d`. R11 extends the wood almost to the guard and removes the narrow gold neck. The blade, scabbard, guard and materials are unchanged. No atlas, runtime, or game installation was changed.
