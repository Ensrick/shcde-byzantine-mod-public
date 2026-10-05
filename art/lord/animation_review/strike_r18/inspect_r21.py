import bpy,json
from pathlib import Path
from mathutils import Vector
out=Path('D:/CodexArtBackups/lord-attack-r21');out.mkdir(exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
rows={}
for f in [0,30,55]:
 scene.frame_set(f);bpy.context.view_layer.update()
 rows[f]={p.name:dict(head=list(p.head),tail=list(p.tail),rotation=list(p.rotation_euler),basis=[list(r) for r in p.matrix_basis],matrix=[list(r) for r in p.matrix]) for p in rig.pose.bones if p.name in ['pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r','hand_l','hand_r'] or 'Shoulder' in p.name}
caps={}
for o in bpy.data.objects:
 if 'Cape' not in o.name and 'cape' not in o.name:continue
 caps[o.name]=dict(type=o.type,hide_render=o.hide_render,hide_viewport=o.hide_viewport,matrix=[list(r) for r in o.matrix_world],modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers],groups=[g.name for g in o.vertex_groups],verts=len(o.data.vertices) if o.type=='MESH' else None,shape_keys=[k.name for k in o.data.shape_keys.key_blocks] if o.type=='MESH' and o.data.shape_keys else [])
(out/'inspection.json').write_text(json.dumps(dict(poses=rows,capes=caps),indent=2))
print('## inspected R20 cape and joint layout',flush=True)
