"""Read-only diagnosis against actual native left-wrist bind, not fitted pose."""
import bpy,json,sys,hashlib,math,numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_release_peak_r84/manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;h.c.ac.play(rig,bpy.data.actions[m['action']]);ctx=SimpleNamespace(rig=rig)
rest=h.b2.arm_rest(rig,'l');rows=[]
for f in (1,11,22,38,53,58,74,98,121):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 up,lo,ha=[ps[n+'_l'] for n in ('upperarm','lowerarm','hand')];hr=h.b2._np(ha.matrix.to_3x3().normalized())
 c=h.b2.arm_candidates(rest,np.asarray(up.head),np.asarray(ha.head)[None,:],hr[None,:,:],np.array((.65,.2,-.7)),h.b2.torso_frame(ctx),np.arange(-180,180.01,.25),twist_max=80,mats=True)
 score=c['wrist_deg']+c['pen']*1000+np.maximum(0,c['bend']-135)*5
 i,j=np.unravel_index(score.argmin(),score.shape)
 rows.append({'frame':f,'actual_native_wrist_deg':h.b2.wrist_bend(ctx,'l'),'fixed_hand_best_wrist_deg':float(c['wrist_deg'][i,j]),'best_twist':float(c['twist'][i,j]),'best_bend':float(c['bend'][i,j]),'best_pen':float(c['pen'][i,j]),'short':float(c['short'][i,j]),'swivel':float(c['swivel'][i,j]),'points':{n:list(ps[n].head) for n in ('upperarm_l','lowerarm_l','hand_l','middle_01_l','index_01_l','pinky_01_l')},'hand_quaternion':list(ha.rotation_quaternion)})
props={}
for n in ('Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
 o=bpy.data.objects[n];props[n]={'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'constraints':[(c.name,c.type) for c in o.constraints],'animation':o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
anatomy=[]
for f in [1+i*.5 for i in range(241)]:
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 fore=(ps['hand_l'].head-ps['lowerarm_l'].head).normalized();knuckle=(ps['middle_01_l'].head-ps['hand_l'].head).normalized()
 anatomy.append({'frame':f,'forearm_to_middle_knuckle_deg':math.degrees(fore.angle(knuckle)),'native_wrist_deg':h.b2.wrist_bend(ctx,'l')})
r={'sha256':m['sha256'],'rows':rows,'props':props,'left_rest_C':rest['C'].tolist(),'anatomical_samples':anatomy,'scope':'Native wrist and actual wrist-to-knuckle direction diagnostics and fixed-wrist/hand two-link reach audition, not a changed candidate.'}
(HERE/'source_diagnosis.json').write_text(json.dumps(r,indent=2)+'\n')
print('## R85 source left wrist',[(r['frame'],round(r['actual_native_wrist_deg'],2),round(r['fixed_hand_best_wrist_deg'],2)) for r in rows],props,flush=True)
print('## R85 actual wrist-to-knuckle angle range',min(r['forearm_to_middle_knuckle_deg'] for r in anatomy),max(r['forearm_to_middle_knuckle_deg'] for r in anatomy),flush=True)
