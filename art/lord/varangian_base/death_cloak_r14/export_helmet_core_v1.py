"""Read-only extraction of helmet proxy and its actual goals/matrices."""
import bpy, sys, json, hashlib, numpy as np
from pathlib import Path
folder = Path(sys.argv[-1]); assert not folder.exists(); folder.mkdir(parents=True)
for ob in bpy.context.scene.objects:
    for mod in ob.modifiers:
        if mod.type == 'CLOTH': mod.show_viewport = False
guard = bpy.data.objects['R14 thin helmet guard']
cloth = bpy.data.objects['Lord_R14_Unified_Native_Cloth']
cl = next(m for m in cloth.modifiers if m.type == 'CLOTH')
group = cloth.vertex_groups[cl.settings.vertex_group_mass]
pins = sorted(v.index for v in cloth.data.vertices if any(x.group == group.index and x.weight > 0 for x in v.groups))
assert len(pins) == 120 and len(guard.data.vertices) == 810
points = np.array([tuple(v.co) for v in guard.data.vertices])
matrices=[]; targets=[]
for step in range(649):
    frame=120+step/2; bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame)); bpy.context.view_layer.update()
    matrices.append(np.array(guard.matrix_world))
    ev=cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh=ev.to_mesh()
    q=np.array([tuple(ev.matrix_world@mesh.vertices[i].co) for i in pins]); ev.to_mesh_clear(); targets.append(q)
    if step%100==0: print('## Helmet core cloud',step,649,flush=True)
np.savez_compressed(folder/'source_cloud.npz',points=points,matrices=np.array(matrices),targets=np.array(targets),pins=np.array(pins))
(folder/'source_cloud.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
 script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),samples=649,pins=120,source='Existing810-vertex outer helmet collision proxy, not Body Head.',
 physics=False,original_file_saved=False),indent=2))
print('## Helmet core extraction complete',flush=True)
