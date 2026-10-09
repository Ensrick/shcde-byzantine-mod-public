"""Read actual saved Cloth settings and retained native sample diagnostics."""
import bpy, hashlib, json
from pathlib import Path

here = Path(__file__).parent
recipe = here.parent / 'rear_cloth_r10/measure_reference_native.py'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(recipe) == 'b8cfcf8a027cfa65a698171c852c9b3e4de2a3780af6ce6c1c9f34b4860d88c2'
exec(compile(recipe.read_text(), str(recipe), 'exec'), globals())
settings = cl.settings
result.update(blender_version=bpy.app.version_string,
              runtime_property_descriptions={k: settings.bl_rna.properties[k].description
                  for k in ['air_damping', 'bending_stiffness', 'bending_damping']},
              measurement_recipe_sha256=sha(__file__),
              source_measurement_recipe_sha256=sha(recipe))
(folder / 'native_fabric_audit.json').write_text(json.dumps(result, indent=2))
