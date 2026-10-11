"""Read-only current native leg-surface capture for armor-clearance diagnosis."""
import bpy, hashlib, json, sys
from pathlib import Path
import numpy as np

REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from protected_skirt import snapshot

source=Path(bpy.data.filepath); sha=hashlib.sha256(source.read_bytes()).hexdigest()
assert sha=='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
names=['Male_Peasant_Legs','Male_Peasant_Body']
objects={};vertices={n:[] for n in names}
for name in names:
    obj=bpy.data.objects[name];state=snapshot(obj);obj.data.calc_loop_triangles()
    objects[name]={'state':state,'triangles':[list(t.vertices) for t in obj.data.loop_triangles],
        'hide_render':obj.hide_render,'hide_viewport':obj.hide_viewport,'visible_get':obj.visible_get(),
        'matrix_world':[list(r) for r in obj.matrix_world],
        'modifiers':[{'name':m.name,'type':m.type,'show_render':m.show_render,'show_viewport':m.show_viewport} for m in obj.modifiers]}
for phase in range(240,361):
    bpy.context.scene.frame_set(phase);bpy.context.view_layer.update()
    for name in names:vertices[name].append(np.array(gk.world_mesh(bpy.data.objects[name])[0]))
np.savez_compressed(out/'native_leg_surfaces.npz',**{n:np.array(v) for n,v in vertices.items()})
(out/'native_leg_surfaces.json').write_text(json.dumps({'source':str(source),'source_sha256':sha,
    'frames':list(range(240,361)),'objects':objects,'scope':'Read-only actual evaluated body/leg surfaces, all carry phases. No skin edits or model save.'},indent=2))
assert all(snapshot(bpy.data.objects[n])==objects[n]['state'] for n in names)
print('## leg clearance native capture',out,flush=True)
