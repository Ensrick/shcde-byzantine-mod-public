"""Target-tracked head/neck overlay, preserving complete R129 attack and equipment."""
import hashlib, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
import verify_rear_draw_r124 as preservation
O=R/'art/border_rider/review/head_target_r130'
CHANGED=('neck_01','Head')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def matrices(rig):
    return {p.name:p.matrix.copy() for p in rig.pose.bones}

def co(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    a=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',a);e.to_mesh_clear()
    a=a.reshape((-1,3));world=np.array(obj.matrix_world)
    return a@world[:3,:3].T+world[:3,3]

def curves(action,exclude=False):
    return [(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points])
        for l in action.layers for s in l.strips for b in s.channelbags for fc in b.fcurves
        if not exclude or not any(fc.data_path.startswith(f'pose.bones["{n}"].rotation_') for n in CHANGED)]

def rotate_pose(pb,q):
    loc=pb.location.copy();scale=pb.scale.copy()
    desired=Matrix.LocRotScale(pb.matrix.translation,q,pb.matrix.to_scale())
    pb.matrix=desired
    pb.location=loc;pb.scale=scale
    bpy.context.view_layer.update()

def track(rig,restq,target):
    head=rig.pose.bones['Head'];neck=rig.pose.bones['neck_01']
    desired=(target-rig.matrix_world@head.matrix.translation).normalized()
    yaw=math.atan2(desired.x,-desired.y);pitch=math.asin(desired.z)
    q=Quaternion(Vector((0,0,1)),yaw)@Quaternion(Vector((1,0,0)),-pitch)@restq
    q=rig.matrix_world.to_quaternion().inverted()@q
    delta=q@head.matrix.to_quaternion().inverted()
    # Share counterrotation between neck and skull, never move their sockets.
    rotate_pose(neck,Quaternion().slerp(delta,.4)@neck.matrix.to_quaternion())
    desired=(target-rig.matrix_world@head.matrix.translation).normalized()
    yaw=math.atan2(desired.x,-desired.y);pitch=math.asin(desired.z)
    q=rig.matrix_world.to_quaternion().inverted()@Quaternion(Vector((0,0,1)),yaw)@Quaternion(Vector((1,0,0)),-pitch)@restq
    rotate_pose(head,q)
    return desired

def main():
    O.mkdir(parents=True,exist_ok=True);(O/'_work').mkdir(exist_ok=True)
    rec=json.loads((R/'art/border_rider/review/attack_timing_r129/timing_receipt.json').read_text())
    results={}
    for name,row in rec['actions'].items():
        rp=R/('art/border_rider/review/shoulder_draw_r127/build_receipt.json' if name=='medium' else f'art/border_rider/review/height_draw_r128/{name}_build_receipt.json')
        native=json.loads(rp.read_text());source=R/native['candidate']
        assert sha(source)==native['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
        inventory=preservation.inventory();original=rig.animation_data.action
        old_curves=curves(original,True)
        affected=[]
        for obj in bpy.data.objects:
            if obj.type!='MESH' or obj.hide_render:continue
            if not (obj.parent==rig or any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers)):continue
            indices={g.index for g in obj.vertex_groups if g.name in CHANGED}
            if indices and any(g.group in indices and g.weight>.0001 for v in obj.data.vertices for g in v.groups):affected.append(obj.name)
        assert affected, 'No actual head surfaces selected'
        n=row['sample_count'];frames=np.linspace(1.,61.,n+1)
        baseline=[]
        bpy.context.scene.frame_set(1)
        restq=(rig.matrix_world@rig.data.bones['Head'].matrix_local).to_quaternion()
        forward_local=restq.inverted()@Vector((0,-1,0))
        slope={'medium':0.,'high':.25,'low':-.23}[name]
        direction=Vector((0,-1,slope)).normalized()
        target=rig.matrix_world@rig.pose.bones['Head'].matrix.translation+direction*5.
        for f in frames:
            bpy.context.scene.frame_set(int(f),subframe=f-int(f))
            baseline.append(dict(matrices=matrices(rig),basis={p.name:p.matrix_basis.copy() for p in rig.pose.bones},
                vertices={s:co(bpy.data.objects[s]) for s in affected},
                gaze=(rig.matrix_world@rig.pose.bones['Head'].matrix).to_quaternion()@forward_local))
        edited=original.copy();edited.name=f'Border_Rider_{name.title()}_Target_Gaze_R130_REVIEW'
        for l in edited.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for fc in list(b.fcurves):
                        if any(fc.data_path.startswith(f'pose.bones["{k}"].rotation_') for k in CHANGED):b.fcurves.remove(fc)
        rig.animation_data.action=edited
        changed={s:[] for s in affected};proof=[];continuity={k:None for k in CHANGED}
        for f,old in zip(frames,baseline):
            bpy.context.scene.frame_set(int(f),subframe=f-int(f))
            for key in CHANGED:rig.pose.bones[key].matrix_basis=old['basis'][key]
            bpy.context.view_layer.update();wanted=track(rig,restq,target)
            new=matrices(rig)
            protected=max(float(np.max(np.abs(np.array(m)-np.array(new[k])))) for k,m in old['matrices'].items() if k not in CHANGED)
            assert protected<4e-6,('Non-head bone changed',name,f,protected)
            angle={k:math.degrees(rig.pose.bones[k].rotation_quaternion.angle) for k in CHANGED}
            angle={k:min(v,360-v) for k,v in angle.items()}
            assert angle['neck_01']<40. and angle['Head']<65.,('Scoped neck rotation bound',name,f,angle)
            actual=(rig.matrix_world@new['Head']).to_quaternion()@forward_local
            error=math.degrees(actual.angle(wanted))
            assert error<.03,('Gaze aim failed',error)
            for key in CHANGED:
                pb=rig.pose.bones[key];q=pb.rotation_quaternion.copy()
                if continuity[key] is not None and q.dot(continuity[key])<0:q.negate()
                pb.rotation_quaternion=q;continuity[key]=q.copy()
                pb.keyframe_insert('rotation_quaternion',frame=float(f))
            for s in affected:changed[s].append(co(bpy.data.objects[s]))
            proof.append(dict(frame=float(f),original_target_error_deg=math.degrees(old['gaze'].angle(wanted)),
                candidate_target_error_deg=error,non_head_bone_error=protected,local_rotation_deg=angle))
        for l in edited.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for fc in b.fcurves:
                        if any(fc.data_path.startswith(f'pose.bones["{k}"].rotation_') for k in CHANGED):
                            for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        assert curves(edited,True)==old_curves
        assert preservation.inventory()==inventory,'Editable model/material drift'
        bpy.context.scene.render.fps=60;bpy.context.scene.render.fps_base=1
        bpy.context.scene.frame_set(1)
        native_out=O/f'_work/Border_Rider_{name.title()}_Gaze_Native_R130.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(native_out),compress=True)
        # Transfer only measured native head-skin deltas into equipped world-space
        # capture keys. The dormant rig in that scene is NOT its render driver.
        equipped=R/row['candidate'];assert sha(equipped)==row['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(equipped))
        inventory=preservation.inventory();protected_meshes,shaders=inventory
        changes=[];max_phase_error=0.
        for s in affected:
            display='BR_R89_Display_'+('Warrior_Part_Upper' if s=='Warrior_Part_Upper_R44_Live' else s)
            obj=bpy.data.objects[display]
            blocks=obj.data.shape_keys.key_blocks
            assert len(blocks)==n,(s,len(blocks),n)
            inv=np.array(obj.matrix_world.inverted())
            for i,block in enumerate(blocks):
                coords=np.empty(len(block.data)*3);block.data.foreach_get('co',coords);coords=coords.reshape((-1,3))
                old=baseline[i]['vertices'][s]
                assert coords.shape==old.shape
                mismatch=float(np.max(np.linalg.norm(coords-old,axis=1)))
                max_phase_error=max(max_phase_error,mismatch)
                assert mismatch<.0001,('Native/display capture mismatch',name,s,i,mismatch)
                delta=changed[s][i]-old
                result=coords+delta@inv[:3,:3].T
                block.data.foreach_set('co',result.astype(np.float32).ravel())
                if i==0:obj.data.vertices.foreach_set('co',result.astype(np.float32).ravel())
            obj.data.update();changes.append(display)
        bpy.context.scene.frame_set(row['start'])
        output=O/f'_work/Border_Rider_{name.title()}_Target_Gaze_R130.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(output))
        after_meshes,after_shaders=preservation.inventory()
        assert after_shaders==shaders
        for key,value in protected_meshes.items():
            if key not in changes:assert after_meshes[key]==value,('Protected mesh drift',key)
        assert sha(source)==native['candidate_sha256'] and sha(equipped)==row['candidate_sha256']
        results[name]=dict(source=row['candidate'],source_sha256=row['candidate_sha256'],
            native_source=native['candidate'],native_source_sha256=native['candidate_sha256'],
            candidate=output.relative_to(R).as_posix(),candidate_sha256=sha(output),
            native_candidate=native_out.relative_to(R).as_posix(),native_candidate_sha256=sha(native_out),
            start=row['start'],sample_count=n,fps=row['fps'],loop_seconds=1.,target_world=list(target),
            forward_local=list(forward_local),changed_bones=list(CHANGED),changed_displays=changes,
            samples=proof,max_native_capture_error_m=max_phase_error,
            max_original_target_error_deg=max(p['original_target_error_deg'] for p in proof),
            max_candidate_target_error_deg=max(p['candidate_target_error_deg'] for p in proof),
            protected_native_curves_exact=True,protected_equipped_meshes=len(protected_meshes)-len(changes),
            materials_preserved=len(shaders),fingers_grips_timing_changed=False,
            cloth='Existing cache retained because body/shoulder motion is unchanged; head/collar contact visual review still required. Not a fresh physics simulation.',
            author_review='pending',installed=False)
        print('## R130 target gaze saved',name,'baseline',results[name]['max_original_target_error_deg'],'new',results[name]['max_candidate_target_error_deg'],flush=True)
    (O/'build_receipt.json').write_text(json.dumps(dict(actions=results,recipe_sha256=sha(__file__),
        author_report="He's headbanging, can you keep his head looking at the target while he does it. The speed is looking better",
        source_commit='228fafdc',author_review='pending',installed=False),indent=2)+'\n',newline='\n')

if __name__=='__main__':main()
