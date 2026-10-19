import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA and sha(AXE)==AXE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
sc=bpy.context.scene
sc.frame_set(0)
bpy.context.view_layer.update()
rows=[]
for o in sc.objects:
    if o.type=='MESH' and (not o.hide_render or 'Shield' in o.name or 'Weapon' in o.name):
        rows.append(dict(name=o.name, visible=not o.hide_render, vertices=len(o.data.vertices),
                         shape_keys=len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,
                         parent=o.parent.name if o.parent else None, bone=o.parent_bone,
                         matrix=[list(r) for r in o.matrix_world], bounds=[list(o.matrix_world@__import__('mathutils').Vector(v)) for v in o.bound_box],
                         materials=[m.name for m in o.data.materials],modifiers=[(m.name,m.type) for m in o.modifiers]))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
record('inventory.json',dict(objects=rows,rig=dict(matrix=[list(r) for r in rig.matrix_world],pelvis=[list(r) for r in rig.matrix_world@rig.pose.bones['pelvis'].matrix]),frames=[sc.frame_start,sc.frame_end],engine=sc.render.engine))
with bpy.data.libraries.load(str(AXE),link=False) as (a,b):
    print('AXE_LIBRARY',a.objects,flush=True)
    b.objects=list(a.objects)
for o in b.objects:
    if o and o.type=='MESH':
        print('AXE_OBJECT',o.name,'vertices',len(o.data.vertices),'bounds',[[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)],'materials',[m.name for m in o.data.materials],flush=True)
print('INVENTORY_READY',flush=True)
