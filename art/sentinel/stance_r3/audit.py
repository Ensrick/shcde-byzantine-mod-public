import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import head_common as h
manifest=json.loads((HERE/'manifest.json').read_text())
def curves(action):
    result={}
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for f in bag.fcurves:
                    digest=hashlib.sha256()
                    for attr in ['co','handle_left','handle_right']:
                        data=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,data);digest.update(data.tobytes())
                    digest.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode());result[(f.data_path,f.array_index)]=digest.hexdigest()
    return result
def rest(rig):return {b.name:[list(map(list,b.matrix_local)),list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None,b.inherit_scale] for b in rig.data.bones}
rig=h.pose_source();geometry={o.name:h.base.digest(h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'};slots={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.data.objects if o.type=='MESH'};skeleton=rest(rig);actions={a.name:curves(a) for a in bpy.data.actions};basis={p.name:p.matrix_basis.copy() for p in rig.pose.bones};arm_world={n:rig.pose.bones[n].matrix.copy() for n in h.carry.ARMS}
bpy.ops.wm.open_mainfile(filepath=str(h.CANDIDATE));rig=bpy.data.objects[h.base.RIG];h.carry.b1.ac.play(rig,bpy.data.actions[h.ACTION]);bpy.context.scene.frame_set(1)
checks={'source_sha256':h.base.sha(h.SOURCE)==manifest['source_sha256'],'candidate_sha256':h.base.sha(h.CANDIDATE)==manifest['candidate_sha256'],'geometry_uv_weights_mounts_preserved':all(h.base.digest(h.base.mesh_state(bpy.data.objects[n]))==v for n,v in geometry.items()),'material_slots_preserved':all([s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==v for n,v in slots.items()),'rest_skeleton_preserved':rest(rig)==skeleton,'original_actions_preserved':all(curves(bpy.data.actions[n])==v for n,v in actions.items()),'protected_body_finger_channels_preserved':all(max(abs(pb.matrix_basis[i][j]-basis[pb.name][i][j]) for i in range(4) for j in range(4))<3e-6 for pb in rig.pose.bones if pb.name not in ['neck_01','Head']),'all_locations_scales_preserved':all((pb.matrix_basis.translation-basis[pb.name].translation).length<1e-6 and (pb.matrix_basis.to_scale()-basis[pb.name].to_scale()).length<1e-6 for pb in rig.pose.bones),'arm_world_poses_preserved':all(max(abs(rig.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4))<3e-6 for n,m in arm_world.items())}
old,new=actions[h.SOURCE_ACTION],curves(bpy.data.actions[h.ACTION]);changed={k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)};allowed={(f'pose.bones["{n}"].rotation_quaternion',j) for n in ['neck_01','Head'] for j in range(4)};checks['only_head_neck_rotation_curves_changed']=changed<=allowed and bool(changed)
alignment=h.measure(rig);checks['gaze_aligns_chest_and_is_level']=abs(alignment['head_to_chest_yaw_deg'])<.01 and abs(alignment['gaze_pitch_deg'])<.01
posing=h.render.unit.Posing();h.carry.b1.ac.play(rig,bpy.data.actions[h.ACTION]);bpy.context.scene.frame_set(1);posing.show(h.render.unit.LOW)
def tree(name):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();assert len(me.vertices)>0 and len(me.loop_triangles)>0
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True);size=[len(me.vertices),len(me.loop_triangles)];ev.to_mesh_clear();return tr,size
bow,_=tree('Sentinel_Bow_Low_Carry');contacts={}
for n in ['CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Look2_Helmet','Look2_Helmet_Skirt']:
    tr,size=tree(n);contacts[n]={'vertices':size[0],'triangles':size[1],'bow_intersection_pairs':len(tr.overlap(bow))}
report={'saved_checks':checks,'alignment':alignment,'head_gear_bow_contacts':contacts,'coverage':'One fresh-saved static standing pose. Actual head and helmet/lappet meshes versus bow; nonempty selections verified. Complete garment-seam contact, continuous animation and all other states are unverified. Face direction uses the rig rest-face -Y convention and is visually checked in matched Cycles views.','author_status':'pending static review'}
(HERE/'audit.json').write_text(json.dumps(report,indent=2));print('## head static audit',json.dumps(report),flush=True);assert all(checks.values()),checks;assert all(v['bow_intersection_pairs']==0 for v in contacts.values()),contacts
