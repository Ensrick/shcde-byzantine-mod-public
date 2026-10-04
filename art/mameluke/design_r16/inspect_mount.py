import bpy,json,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['candidate']);bpy.context.view_layer.update()
for n in m['shield_parts']:
 o=bpy.data.objects[n];print('## shield',n,'world',list(map(list,o.matrix_world)),'dims',list(o.dimensions),'hidden',o.hide_get(),'hide_render',o.hide_render)
 for s in o.material_slots:
  bs=next(n for n in s.material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');print('## material',s.material.name,'alpha',bs.inputs['Alpha'].default_value,'alpha linked',bs.inputs['Alpha'].is_linked,'base',[l.from_node.name for l in bs.inputs['Base Color'].links])
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];p=rig.matrix_world@rig.pose.bones['hand_l'].matrix;print('## handmatrix',list(map(list,p)),'grip',list(p@Vector(m['hand_grip_anchor_local'])))
