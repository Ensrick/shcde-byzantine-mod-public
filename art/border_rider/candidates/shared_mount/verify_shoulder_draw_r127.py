"""Fresh saved motion checks and deeper-draw baseline regression for R127."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_shoulder_draw_r127 as action
import verify_rear_draw_r124 as original_verify
from mathutils.bvhtree import BVHTree
base=action.base;build=action.build;OUT=action.OUT

def main():
    rec=json.loads((OUT/'build_receipt.json').read_text())
    proof=json.loads((OUT/'_work/bake_proof.json').read_text())
    source=base.REPO/rec['source_scene'];candidate=base.REPO/rec['candidate']
    assert base.sha(source)==rec['source_sha256'];assert base.sha(candidate)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source));before=original_verify.inventory()
    source_rig=bpy.data.objects[base.br.RIG];bpy.context.scene.frame_set(1)
    legs=build.matrices(source_rig,['thigh_r','calf_r','foot_r','thigh_l','calf_l','foot_l'])
    bpy.ops.wm.open_mainfile(filepath=str(candidate));after=original_verify.inventory()
    assert before==after,'Original mesh/UV/weights/material network drift'
    rig=bpy.data.objects[base.br.RIG];assert rig.animation_data.action.name==rec['action']
    setup=json.loads((build.OUT/'rig_checks.json').read_text())
    native=action.native_checks(setup,rig,proof['source'])
    socket=Matrix(rec['socket_hand_local']);spear=bpy.data.objects['BR_Spear']
    rows=[];bone_error=0.;compares=0;hip_delta=0.;hip_origin_error=0.;leg_shift=0.;leg_turn=0.
    for row in proof['baseline']:
        f=row['frame'];bpy.context.scene.frame_set(f)
        for n,m in row['basis'].items():
            if n in proof['allowed']:continue
            error=np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)))
            assert error<4e-6,('Protected bone drift',f,n,float(error))
            bone_error=max(bone_error,float(error));compares+=1
        actual=build.matrices(rig,['pelvis'])['pelvis'];old=Matrix(row['pelvis'])
        delta=math.degrees(old.to_quaternion().rotation_difference(actual.to_quaternion()).angle);delta=min(delta,360-delta)
        origin=(actual.translation-old.translation).length
        assert delta<=6.001 and origin<4e-6,('Seat rock or origin changed',f,delta,origin)
        hip_delta=max(hip_delta,delta);hip_origin_error=max(hip_origin_error,origin)
        for n,m in row['basis'].items():
            if n not in proof['allowed']:continue
            current=rig.pose.bones[n].matrix_basis;original=Matrix(m)
            assert (current.translation-original.translation).length<5e-6,('Joint translated',f,n)
            assert (current.to_scale()-original.to_scale()).length<5e-6,('Limb scaled',f,n)
    for i in range(121):
        f=1+i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        hand=build.matrices(rig,['hand_r'])['hand_r'];P=(rig.matrix_world@hand@socket).translation
        D=spear.matrix_world.to_3x3().col[2].normalized();angle=math.degrees(D.angle(Vector((0,-1,0))))
        assert angle<.65,('Spear alignment changed',f,angle)
        current_legs=build.matrices(rig,legs.keys())
        for n,m in current_legs.items():
            shift=(m.translation-legs[n].translation).length
            turn=math.degrees(legs[n].to_quaternion().rotation_difference(m.to_quaternion()).angle);turn=min(turn,360-turn)
            assert shift<.025 and turn<.05,('Excessive attached leg motion',f,n,shift,turn)
            leg_shift=max(leg_shift,shift);leg_turn=max(leg_turn,turn)
        for side in ('r','l'):
            for a,b in (('thigh','calf'),('calf','foot')):
                original=(legs[a+'_'+side].translation-legs[b+'_'+side].translation).length
                now=(current_legs[a+'_'+side].translation-current_legs[b+'_'+side].translation).length
                assert abs(now-original)<4e-6,('Leg length changed',f,a,b,now,original)
        rows.append(dict(frame=f,grip=list(P),shaft=list(D),shaft_angle_deg=angle))
    back=Vector(rows[24]['grip']);reach=Vector(rows[50]['grip']);ready=Vector(rows[0]['grip'])
    oldproof=json.loads((action.prior.OUT/'_work/sampled_motion_proof.json').read_text())['direction_checks_samples']
    oldback=Vector(oldproof[12]['grip']);oldreach=Vector(oldproof[32]['grip']);oldready=Vector(oldproof[0]['grip'])
    oldstroke=oldback.y-oldreach.y;stroke=back.y-reach.y
    # Baseline must fail this explicit visible-increase regression first.
    assert oldstroke<.78,'Unexpected prior action baseline'
    assert stroke>.78,('New stroke not noticeably longer',stroke)
    assert back.y-oldback.y>.075,('Insufficient actual added draw',back.y-oldback.y)
    desired=Vector(rec['original_spatial_goal'])
    result=dict(candidate_sha256=rec['candidate_sha256'],original_meshes_preserved=len(before[0]),original_shader_networks_preserved=len(before[1]),
        sampled_native_contact_poses=len(native['samples']),sampled_shaft_poses=len(rows),
        protected_bone_comparisons=compares,max_protected_bone_error=bone_error,
        hip_rock_max_deg=hip_delta,seat_origin_error_m=hip_origin_error,attached_leg_max_shift_m=leg_shift,leg_max_orientation_change_deg=leg_turn,
        max_fist_error_m=max(x['fist_error_m'] for x in native['samples']),max_shaft_angle_deg=max(x['shaft_angle_deg'] for x in rows),
        max_joint_rotation_speed_deg_s=native['max_joint_rotation_speed_deg_s'],loop_closure_deg=native['loop_closure_deg'],
        actual_windup=list(back),actual_delivery=list(reach),actual_entry=list(ready),
        added_rear_draw_m=back.y-oldback.y,stroke_m=stroke,previous_stroke_m=oldstroke,
        prepare_travel_m=back.y-ready.y,previous_prepare_travel_m=oldback.y-oldready.y,
        original_spatial_goal_error_m=(back-desired).length,requested30cm_goal_reached=False,
        deeper_draw_regression=dict(baseline='RED below0.78m stroke',candidate='GREEN above0.78m stroke and0.075m added draw'),
        native_summary={k:v for k,v in native.items() if k!='samples'},
        checks_adapter='Existing R45 native arm/contact checks,61 frames; pelvis/legs separately audited:6deg fixed-origin hip rock, no socket translation/stretch, original leg orientations and bounded25mm shift; horse unchanged',
        coverage_limit='Sampled native right-arm/fist/shaft and contact checks, source model preservation; not clinical whole-body certification, continuous collision proof or author approval',
        verifier_sha256=base.sha(Path(__file__)),author_review='pending',installed=False)
    (OUT/'_work/native_contact_samples.json').write_text(json.dumps(native,indent=2)+'\n',newline='\n')
    (OUT/'saved_motion_audit.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print('## R127 native full loop checked',json.dumps(result),flush=True)

if __name__=='__main__':main()
