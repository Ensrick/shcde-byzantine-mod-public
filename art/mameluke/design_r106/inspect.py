from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
S=json.loads((H.parent/'design_r104/scene_receipt.json').read_text(encoding='utf-8'));assert a.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1);r=bpy.data.objects[a.ACTOR];w=bpy.data.objects[a.SWORD]
points=a.surface(w);center=points.mean(0);ev,axes=np.linalg.eigh(np.cov((points-center).T));axis=axes[:,-1];t=(points-center)@axis
data={'profile':json.loads(r['cataphract_arm_guard_setup']),'bones':{b.name:{'head':list(r.matrix_world@b.head),'tail':list(r.matrix_world@b.tail),'basis':[list(q) for q in b.matrix_basis],'posed':[list(q) for q in b.matrix],'angles_deg':list(np.degrees(b.rotation_euler)),'parent':b.parent.name if b.parent else None} for b in r.pose.bones if b.name in a.CHAIN or b.name in ['upperarm_r','lowerarm_r','hand_r','pelvis'] or b.name.startswith('CAT_R1_ARM_R')},'sword':{'center':center.tolist(),'axis':axis.tolist(),'ends':[(center+axis*t.min()).tolist(),(center+axis*t.max()).tolist()],'matrix':[list(q) for q in w.matrix_world]},'visible':{o.name:list(o.dimensions) for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render},'native':S['scene'],'sha256':S['scene_sha256']}
(H/'inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('## native anatomy inventory',json.dumps({k:data[k] for k in ['profile','bones','sword']}),flush=True)
