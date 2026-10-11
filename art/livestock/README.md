# Pig and sheep source assets

The original, unmodified Pig and Sheep `.blend` files here came from
[Quaternius's Farm Animal Pack](https://quaternius.com/packs/farmanimal.html).
The author's distributed `License.txt` states CC0 1.0. The source archive hash,
individual file hashes and paths are in `source_inventory.json`.

Headless Blender 4.4 successfully opened both sources. Each contains one
armature and one body mesh. Pig has 283 vertices / 298 polygons; Sheep has
307 vertices / 326 polygons. Both contain Idle, Walk, WalkSlow, Run, Jump and
Death actions. Their `.blend` materials use solid colours; broken/unpacked
source image paths are present but are not needed for the current solid look.
The six `*_source_*.png` views are fixed-camera Workbench inspections of the
unaltered meshes, not 2.5D game renders.

These meshes have conspicuously faceted, low-poly bodies. Treat them as
**animation/shape donors or first placeholders**, not approved game art. Before
sprites, compare their native-size silhouettes and texture quality against
the existing cow/deer art, refine geometry/materials on separate derived
copies if needed, then obtain the author's multi-angle 3D approval. Do not
overwrite the original sources. The Butcher worker/building and both pasture
buildings still need their own art.

Inventory command from the repo root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background --factory-startup art/livestock/sources/quaternius_farm_animals/Blends/Pig.blend --python art/livestock/inventory_source.py -- --output art/livestock/sources/quaternius_farm_animals/Pig.inventory.json
```

Change `Pig` to `Sheep` for the other source. `preview_source.py` uses the
same Blender invocation with `--output-prefix art/livestock/.../Pig_source`.
Its output prefix resolves against the repository even when Blender changes
its render working directory.
