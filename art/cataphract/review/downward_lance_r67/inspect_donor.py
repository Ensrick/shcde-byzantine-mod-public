"""Read the exact approved Border Rider downward action without changing it."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
case=json.loads((H/'case.json').read_text(encoding='utf-8'));p=R/case['requested_source']
manifest={'native_sha256':case['source_sha256']}
approval={'candidate_sha256':case['approved_equipped_scene_sha256'],'author_words':'Great!'}
assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['native_sha256']
assert '3D-APPROVED' in (R/case['source_approval']).read_text(encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE' and o.pose.bones.get('hand_r'))
horse=next(o for o in sc.objects if o.type=='ARMATURE' and o.pose.bones.get('Torso2'))
receipt=json.loads((R/'art/border_rider/review/underhand_stab_r118/build_receipt.json').read_text(encoding='utf-8'))
receipt['reference']['file']='art/shared_humanoid/assets/UAL1_Standard.glb'
hand_local=Matrix(receipt['socket_hand_local'])
assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,49,24)
names=['pelvis','spine_01','spine_02','spine_03','clavicle_r','clavicle_l','neck_01','Head','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','upperarm_r','lowerarm_r','hand_r']
assert all(rig.pose.bones.get(n) for n in names),names
candidates=[o for o in sc.objects if o.type=='MESH' and any(s in o.name.lower() for s in ['spear','lance']) and not o.hide_render]
print('## donor scene',sc.frame_start,sc.frame_end,sc.render.fps,'weapons',[(o.name,len(o.data.vertices)) for o in candidates],flush=True)
# A pole mesh is the longest visible spear/lance selection, measured in world space.
def weapon(o):
 q=np.array([list(o.matrix_world@v.co) for v in o.data.vertices]);a=np.linalg.svd(q-q.mean(0))[2][0];return float(np.ptp(q@a)),q,a
sc.frame_set(sc.frame_start);bpy.context.view_layer.update()
length,spear,q,axis=max((weapon(o)[0],o,*weapon(o)[1:]) for o in candidates)
if axis[1]>0:axis=-axis
palm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix@hand_local).translation
station=(float(np.array(palm)@axis)-float((q@axis).min()))/length
samples=[]
for f in np.linspace(sc.frame_start,sc.frame_end,101):
 sc.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update()
 seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix).inverted()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix@hand_local
 qa=np.array([list(o) for o in (spear.matrix_world@v.co for v in spear.data.vertices)])
 direction=np.linalg.svd(qa-qa.mean(0))[2][0]
 if direction[1]>0:direction=-direction
 direction=seat.to_3x3()@Vector(direction.tolist())
 samples.append({'frame':float(f),'cat_frame':len(samples),'palm':list(seat@hand.translation),'direction':list(direction.normalized()),'bones':{n:{'head':list(seat@(rig.matrix_world@rig.pose.bones[n].head)),'tail':list(seat@(rig.matrix_world@rig.pose.bones[n].tail)),'basis':list(map(list,rig.pose.bones[n].matrix_basis)),'evaluated_matrix':list(map(list,rig.pose.bones[n].matrix))} for n in names}})
result={'source':str(p.relative_to(R)),'sha256':manifest['native_sha256'],'approved_equipped_scene_sha256':approval['candidate_sha256'],'approval':'art/border_rider/review/underhand_stab_r118/README.md','author_words':approval['author_words'],'range':[sc.frame_start,sc.frame_end],'fps':sc.render.fps,'period_seconds':(sc.frame_end-sc.frame_start)/sc.render.fps,'underlying_human_source':receipt['reference'],'pole':{'object':spear.name,'length_m':length,'grip_fraction_from_butt':station},'rest_bones':{n:list(map(list,rig.data.bones[n].matrix_local)) for n in names},'samples':samples}
palm_rows=np.array([s['palm'] for s in samples]);assert np.max(np.ptp(palm_rows,axis=0))>.5,'Donor is static; wrong evaluation frame range'
(H/'donor_samples.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## donor measurements',result['pole'],'action',rig.animation_data.action.name,'timing',result['period_seconds'],flush=True)
