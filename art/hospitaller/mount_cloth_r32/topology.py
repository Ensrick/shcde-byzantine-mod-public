"""Verify donor vertex/UV correspondence before treating old drape as same mesh."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--standing',type=Path,required=True)
p.add_argument('--mount',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not a.out.exists()
sha = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
def inventory(scene,frame,names):
    bpy.ops.wm.open_mainfile(filepath=str(scene))
    s = bpy.context.scene
    for obj in s.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport = mod.show_render = False
    s.frame_set(frame)
    out = {}
    for role,name in names.items():
        obj = bpy.data.objects[name]
        obj.hide_viewport = False
        obj.hide_set(False)
        bpy.context.view_layer.update()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        uv = np.zeros((len(mesh.vertices),2))
        counts = np.zeros(len(mesh.vertices))
        for loop,entry in zip(mesh.loops,mesh.uv_layers.active.data):
            uv[loop.vertex_index] += entry.uv
            counts[loop.vertex_index] += 1
        uv /= np.maximum(counts,1)[:,None]
        out[role] = dict(uv=uv,polygons=len(mesh.polygons),vertices=len(mesh.vertices))
        evaluated.to_mesh_clear()
    return out
standing = inventory(a.standing,241,{role:'Hospitaller '+role+' | baked display' for role in ('back cape','shoulder mantle')})
mount = inventory(a.mount,1,{role:'R24 chest-carried '+role for role in standing})
rows = {}
for role,source in standing.items():
    target = mount[role]
    assert source['vertices'] == target['vertices']
    error = np.linalg.norm(source['uv']-target['uv'],axis=1)
    rows[role] = dict(vertices=source['vertices'],standing_polygons=source['polygons'],
        mount_polygons=target['polygons'],uv_pointwise_maximum=float(error.max()),
        vertices_over_1e5=int((error>1e-5).sum()))
a.out.write_text(json.dumps(dict(standing_sha256=sha(a.standing),mount_sha256=sha(a.mount),results=rows,
    limitations=['UV-index agreement does not prove anatomical fit or a complete geometry correspondence']),indent=2)+'\n')
print(json.dumps(rows))
