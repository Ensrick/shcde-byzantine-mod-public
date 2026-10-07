# Transfer Cloth R22

State: **PROPOSED**, mount-only guided native cloth study on the shown R21
transfer. Dismount remains the R21 draft; its new cloth pass follows author
review of this mount. No new mounted action, sprites or installation.

## Source And Scope

See [DESIGN.md](DESIGN.md) for exact R21 scene hashes and the author's direction.
The source commit is `92fd72a1`. No newly acquired asset is used. Existing source
provenance and restrictions, including the horse's CC BY-NC-SA restriction,
remain unchanged; model data and renders stay outside Git.

The rider, horse, sheathed sword, three shield assemblies, lance handoff, body
skirt keys and existing materials are preserved. R22 adds separate coarse
native mantle/cape controls and frozen copies of the detailed visible garments.
The original fitted R21 garments remain hidden checkpoints, not overwritten.

## Recipe

- Native cages: 377 mantle and 1353 cape vertices, using the source control
  topology and matching vertices of the fitted detail surface. The UV mapping
  was independently verified: maximum difference below 1.3e-7, identity mapping.
- Detailed surfaces: 2850 mantle and 10530 cape vertices, retaining topology,
  UVs, material slots and the fabric-bound paint-coordinate attribute.
- Graded soft support is a deliberate guide, not freely hanging calibrated
  fabric: mantle .70 to .40, cape .60 to .30, fully sewn first 29/41 collar points.
  Support follows the unchanged R21 rider. Pin stiffness 3, goal damping 40,
  quality 18, air damping 10, bending 4/5 are this trial's assumptions.
- Actual equipped body, horse, saddle, barding, selected shield and sheathed
  sword surfaces form a dedicated collision collection. Native quality 12
  collision, 8 mm cloth margin, 6 mm self margin and low friction. No blanket
  inflated replacement collision volume; floor collision is not included.
- One isolated forward headwind, strength 8 with cloth response .06 and zero
  noise. Existing force fields are excluded. Forty-eight held pre-roll frames
  precede the unchanged 144-frame 24 fps transfer.
- The native cage displacement is embedded into the detailed source surface
  through fixed barycentric triangles. Its offset is not reoriented by a full
  deforming triangle frame; dense contact must be checked separately.
- Each of 144 detailed states is saved as an absolute shape key. All native
  Cloth/Collision modifiers are disabled in the final frozen candidate.
  Render workers need no callbacks or live cache replay.

## What Did Not Work

Internal trial A, with collar-only/low soft support, visibly crumpled in the
four-angle proof. Its cape departed from its fitted target by 829 mm and its
native collar drift reached 9 mm. Native body/sheath crossings remained. This
is a rejected internal trial, not an input for sprites.

Read-only diagnosis verified the cage's UV/index mapping and compared native
cage contacts against the source and detailed display. The failure was not an
index reorder. B changes the support/damping/bending recipe, not body motion:
cape deviation 129 mm, mantle 218 mm, sewn collar error below 0.2 micrometres.
Several settings changed together; this is not proof that damping alone cured
the problem or a universal cloth preset. Remaining contact counts live in the
manifest; native baking alone does not certify clearance.

## Reproduce

Use caller-supplied paths for Blender 5.2, Python, private R21 source, a fresh
private output directory, the native palette JSON and a font. Run one GPU
render worker at a time. The shared R21 renderer is read-only, without calling
the appearance selector that would reactivate the original mounted props.

```powershell
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_cloth_r22/build.py -- --source $R21Mount --out $Out --guided --quality 18
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_cloth_r22/audit.py -- --source $R21Mount --candidate "$Out/crusader_mount_cloth_r22.blend" --samples "$Out/native_samples.npz" --out "$Out/audit.json"
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_mount_cloth_r22.blend" --out "$Out/review_raw" --step 2 --views front_left left back_left right
& $Python art/hospitaller/mount_cloth_r22/compose.py --raw "$Out/review_raw" --out "$Out/review" --palette $Palette --font $Font
```

The palette is the game's own index 1 pixel tint. Cycles lighting, material
flags, Standard/None exposure 0 and fixed cameras match R21. Two paired-view
GIFs remain below 5 MB each, plus a four-view phase sheet.

The reopened audit compares every old mesh/action, packed images, rig rest
matrices, detail UV/material/paint data, and actual sampled triangle crossings.
It is not continuous containment, all-facing contact, clinical anatomy or game
timing certification. Source contact problems are not erased by retaining its
motion. There is no new mounted idle to establish a cloth transition join yet.
