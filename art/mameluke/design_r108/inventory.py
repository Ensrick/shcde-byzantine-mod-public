from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
rows={}
for key in SOURCES:
    z=opened(key);r=bpy.data.objects.get(a.ACTOR) or bpy.data.objects['Shared_Humanoid_CC0_Rig']
    h=bpy.data.objects[a.HORSE]
    before={b.name:np.array(b.matrix_basis) for b in r.pose.bones}
    row={'scene':z['scene'],'sha256':z['scene_sha256'],'actor':r.name,'frames':[bpy.context.scene.frame_start,bpy.context.scene.frame_end],
      'actions':{o.name:o.animation_data.action.name if o.animation_data and o.animation_data.action else None for o in [r,h,bpy.data.objects[a.SWORD],bpy.data.objects[a.SHIELD],bpy.data.objects[LANCE]]},
      'controls':{b.name:{'basis':matrix(b.matrix_basis),'euler_deg':[float(v*180/np.pi) for v in b.rotation_euler],'parent':b.parent.name if b.parent else None,'deform':b.bone.use_deform} for b in r.pose.bones if 'ARM_R' in b.name},
      'hand':matrix(r.pose.bones['hand_r'].matrix),'actor_world':matrix(r.matrix_world),
      'held_weapon_mounts':{n:matrix((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects[n].matrix_world) for n in [a.SWORD,LANCE]},
      'lance_related':{o.name:{'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'type':o.type,'dimensions':list(o.dimensions)} for o in bpy.context.scene.objects if any(t in o.name.lower() for t in ['lance','tassel'])},
      'visible_meshes':[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render],
      'rest_hash':a.g.rest(r),'constraints':a.snapshot()['constraints'][r.name]}
    a.frame(73)
    row['moving_midphase']={n:a.err(r.pose.bones[n].matrix_basis,v) for n,v in before.items() if a.err(r.pose.bones[n].matrix_basis,v)>2e-5}
    rows[key]=row
    print('## inventory',key,r.name,row['frames'],'controls',[(n,[round(x,2) for x in d['euler_deg']]) for n,d in row['controls'].items() if 'Hinge' in n or 'End' in n],'lance hidden',bpy.data.objects[LANCE].hide_render,flush=True)
write('inventory.json',rows)
