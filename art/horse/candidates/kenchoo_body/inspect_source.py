"""Blender 4.4 headless geometry/rig inspection of the Kenchoo horse source."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE / "_work"
SRC = OUT / "source" / "source" / "horse.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
objects = []
for ob in bpy.data.objects:
    row = {"name": ob.name, "type": ob.type, "parent": ob.parent.name if ob.parent else None}
    if ob.type == 'MESH':
        corners = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        row.update(verts=len(ob.data.vertices), faces=len(ob.data.polygons),
                   bounds_world=[[round(min(v[i] for v in corners),4),round(max(v[i] for v in corners),4)] for i in range(3)],
                   materials=[m.name if m else None for m in ob.data.materials],
                   groups=[g.name for g in ob.vertex_groups],
                   modifiers=[(m.name,m.type,m.object.name if m.type=='ARMATURE' and m.object else None) for m in ob.modifiers])
    if ob.type == 'ARMATURE':
        row['bones'] = [{"name":b.name,"parent":b.parent.name if b.parent else None,
                         "head":[round(x,4) for x in b.head_local],"tail":[round(x,4) for x in b.tail_local]}
                        for b in ob.data.bones]
    objects.append(row)
actions=[]
for a in bpy.data.actions:
    actions.append({"name":a.name,"frame_range":list(a.frame_range),"fcurves":len(a.fcurves) if hasattr(a,'fcurves') else None})
result={"source":str(SRC),"objects":objects,"actions":actions,
        "materials":[{"name":m.name,"nodes": [(n.type,n.image.filepath if n.type=='TEX_IMAGE' and n.image else None) for n in m.node_tree.nodes] if m.use_nodes else []} for m in bpy.data.materials]}
(OUT/'source_inspect.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'source_import.blend'))
print(json.dumps({"objects":[(o['name'],o['type'],o.get('verts'),len(o.get('bones',[]))) for o in objects],"actions":actions},indent=2))
