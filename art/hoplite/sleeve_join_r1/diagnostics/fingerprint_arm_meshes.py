"""Read-only fingerprint of the arm/sleeve/tunic meshes in a scene (geometry, weights, modifiers)."""
import bpy, json, sys, hashlib
from pathlib import Path

H = Path(__file__).resolve().parent
tag = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'scene'
rows = {}
for n in ['Male_Peasant_Body', 'Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R', 'Hoplite_Shoulder_Cover_L', 'Hoplite_Shoulder_Cover_R']:
    o = bpy.data.objects.get(n)
    if not o:
        rows[n] = None
        continue
    me = o.data
    g = {'v': [tuple(round(x, 6) for x in v.co) for v in me.vertices], 'f': [tuple(f.vertices) for f in me.polygons],
         'w': [[(o.vertex_groups[a.group].name, round(a.weight, 5)) for a in v.groups] for v in me.vertices]}
    rows[n] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'mesh_name': me.name,
               'geometry_weights_sha256': hashlib.sha256(json.dumps(g).encode()).hexdigest(),
               'modifiers': [(m.name, m.type, m.show_render) for m in o.modifiers],
               'hide_render': o.hide_render, 'materials': [s.material.name if s.material else None for s in o.material_slots]}
(H / 'out' / f'fingerprint_{tag}.json').write_text(json.dumps({'file': bpy.data.filepath, 'objects': rows}, indent=1))
print('FINGERPRINT', json.dumps(rows), flush=True)
