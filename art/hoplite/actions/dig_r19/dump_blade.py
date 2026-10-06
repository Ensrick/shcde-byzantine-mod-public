"""Read-only: write the shovel's iron blade vertices in the tool frame (object local) to blade_points.json."""
import bpy, json
from pathlib import Path

H = Path(__file__).resolve().parent
o = bpy.data.objects['B3_Shovel']
iron = {i for f in o.data.polygons if o.data.materials[f.material_index].name == 'B2_Shovel_Iron' for i in f.vertices}
pts = [list(o.data.vertices[i].co) for i in sorted(iron)]
assert pts, 'No iron blade vertices'
zs = [p[2] for p in pts]
(H / 'blade_points.json').write_text(json.dumps({'source': bpy.data.filepath, 'object': o.name, 'points': pts,
                                                 'z_range': [min(zs), max(zs)], 'scale': list(o.matrix_world.to_scale())}, indent=1))
print('BLADE', len(pts), min(zs), max(zs), [round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)], flush=True)
