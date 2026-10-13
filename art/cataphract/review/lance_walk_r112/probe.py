"""Read-only native source identification, held-weapon coordinates and cuff match."""
from pathlib import Path
import bpy, sys, json, numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sources={'walk':n.read(H.parent/'scale_movement_r92/walk_scene_receipt.json'),
         'lance':n.read(H.parent/'scale_lance_r93/scene_receipt.json'),
         'helmet':n.read(H.parent/'helmet_steel_r108/scene_receipt.json')}
rows={}
for label,rec in sources.items():
 p=R/rec['scene'];assert n.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
 row={'source':rec['scene'],'sha256':rec['scene_sha256'],'frame_range':[s.frame_start,s.frame_end],'fps':s.render.fps,'objects':[]}
 for o in s.objects:
  if any(t in o.name.lower() for t in ['lance','mace','socket','palm','helmet','torso','boots','hands']):
   a={'name':o.name,'type':o.type,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'basis':n.c.matrix(o.matrix_basis),'world':n.c.matrix(o.matrix_world),'inverse':n.c.matrix(o.matrix_parent_inverse),'material_slots':[(slot.link,slot.material.name if slot.material else None) for slot in o.material_slots]}
   if o.type=='MESH':
    a['vertices']=len(o.data.vertices);a['raw_bounds']=[np.array([v.co[:] for v in o.data.vertices]).min(0).tolist(),np.array([v.co[:] for v in o.data.vertices]).max(0).tolist()];a['mesh_signature']=n.c.mesh_hash(o)
   row['objects'].append(a)
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];row['right_bones']={name:{'head':list(rig.matrix_world@rig.pose.bones[name].head),'tail':list(rig.matrix_world@rig.pose.bones[name].tail),'basis':n.c.matrix(rig.pose.bones[name].matrix_basis)} for name in ['upperarm_r','lowerarm_r','hand_r','CAT_R1_ARM_R_Twist','CAT_R1_ARM_R_End'] if name in rig.pose.bones}
 if label=='walk':
  patch=n.read(H.parent/'wrist_connection_r111/_work/reference_patch.json');match={}
  for donor,p in patch['parts'].items():
   suffix='boots' if 'boots' in donor else 'Torso';o=bpy.data.objects['R92_Cataphract_R83_Full_Original_'+suffix];ids=np.array(p['changed_vertex_ids']);q=np.array([v.co[:] for v in o.data.vertices],np.float32)
   match[o.name]={'exact_target_original_coordinates':bool(np.array_equal(q[ids],np.array(p['original_positions'],np.float32))),'total_vertices':len(q),'target_vertices':len(ids),'has_guard_twist_group':'CAT_R1_ARM_R_Twist' in o.vertex_groups}
  row['cuff_patch_match']=match
 rows[label]=row;print('## R112 native source identified',label,[(o['name'],o['parent'],o['hidden']) for o in row['objects'] if 'Mace' in o['name'] or 'Lance' in o['name'] or 'Socket' in o['name']],flush=True)
(H/'source_inventory.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
