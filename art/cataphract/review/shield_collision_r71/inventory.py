from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();out={'objects':{},'phases':[]}
for o in s.objects:
 if any(x in o.name.lower() for x in ['shield','strap','palm']):
  out['objects'][o.name]={'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'vertices':len(o.data.vertices) if o.type=='MESH' else 0,'visible':not o.hide_render and not o.hide_get(),'constraints':[(c.type,getattr(c,'subtarget','')) for c in o.constraints],'matrix':np.array(o.matrix_world).tolist(),'modifiers':[(m.name,m.type,m.show_viewport) for m in o.modifiers]}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];out['bones']=[b.name for b in rig.pose.bones]
for f in [1,15,29,41,49,61,73,113,193]:
 s.frame_set(f);bpy.context.view_layer.update();out['phases'].append({'frame':f,'shield_objects':{o.name:np.array(o.matrix_world).tolist() for o in s.objects if 'shield' in o.name.lower() and not o.hide_render},'left_bones':{b.name:{'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail)} for b in rig.pose.bones if any(x in b.name for x in ['upperarm_l','lowerarm_l','hand_l'])}})
(H/'inventory.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('## shield objects',json.dumps(out['objects']),flush=True);print('## left bones',out['phases'][-1]['left_bones'],flush=True)
