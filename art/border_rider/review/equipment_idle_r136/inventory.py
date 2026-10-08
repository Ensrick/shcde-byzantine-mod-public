"""Read-only current captured/native source identity and key clocks."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world
rows=json.loads((O/'inputs.json').read_text());out=[]
for row in rows:
 if row['id'] not in ['medium','riding_native','medium_native','relaxed','selected','death','moving_aim_0']:continue
 p=R/row['source'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 names=[o for o in sc.objects if not o.hide_render and o.type in ('MESH','CURVE')]
 r={'id':row['id'],'frames':[sc.frame_start,sc.frame_end],'objects':[],'bones':{}}
 for o in names:
  if not any(x in o.name for x in ['Tack','Bow','Case','Suspension','Spear','String','Shield','Shiel']):continue
  a=world(o);k=o.data.shape_keys if o.type=='MESH' else None
  r['objects'].append({'name':o.name,'vertices':len(a),'parent':o.parent.name if o.parent else None,'min':a.min(0).tolist(),'max':a.max(0).tolist(),'materials':[m.name if m else None for m in o.data.materials],'key_count':len(k.key_blocks) if k else 0,'clock': [{'expression':d.driver.expression,'path':d.data_path} for d in k.animation_data.drivers] if k and k.animation_data else [],'matrix':np.array(o.matrix_world).tolist()})
 for rig in [o for o in sc.objects if o.type=='ARMATURE']:
  r['bones'][rig.name]={b.name:{'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail),'matrix':np.array(rig.matrix_world@b.matrix).tolist()} for b in rig.pose.bones if b.name in ['Torso2','pelvis','spine_03','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l']}
 out.append(r);print('## inventory',row['id'],len(names),'visible objects',sc.frame_start,sc.frame_end,flush=True)
(O/'inventory.json').write_text(json.dumps(out,indent=2)+'\n')
