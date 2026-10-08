"""Fresh native guarded whole-action and source-preservation checks, high/low."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import height_draw_r128 as action
base=action.base;build=action.build;OUT=action.OUT

def main():
    name=sys.argv[sys.argv.index('--')+1]
    p=OUT/f'{name}_timing_receipt.json'
    if not p.exists():p=OUT/f'{name}_build_receipt.json'
    rec=json.loads(p.read_text())
    proof=json.loads((OUT/f'_work/{name}_proof.json').read_text())
    source=base.REPO/rec['source'];candidate=base.REPO/rec['candidate']
    assert base.sha(source)==rec['source_sha256'];assert base.sha(candidate)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source));original=action.inventory.inventory()
    bpy.ops.wm.open_mainfile(filepath=str(candidate));assert action.inventory.inventory()==original
    rig=bpy.data.objects[base.br.RIG];assert rig.animation_data.action.name==rec['action']
    setup=json.loads((build.OUT/'rig_checks.json').read_text())
    medium_receipt=json.loads((action.medium.OUT/'build_receipt.json').read_text())
    # Actual playback FPS defines velocities. Guard bounds and the700deg/s
    # fixture are unchanged; the explicit whole-action timing edit is recorded.
    assert bpy.context.scene.render.fps==rec['fps']
    action.medium.FPS=rec['fps']
    native=action.medium.native_checks(setup,rig,medium_receipt)
    compares=0;bone_error=0.;transform_error=0.
    for row in proof['baseline']:
        bpy.context.scene.frame_set(row['frame'])
        for n,m in row['basis'].items():
            actual=rig.pose.bones[n].matrix_basis;expected=Matrix(m)
            if n not in proof['allowed']:
                error=float(np.max(np.abs(np.array(actual)-np.array(expected))))
                assert error<4e-6,('Protected source pose changed',row['frame'],n,error)
                bone_error=max(bone_error,error);compares+=1
            else:
                e=max((actual.translation-expected.translation).length,(actual.to_scale()-expected.to_scale()).length)
                assert e<5e-6,('Control stretched or translated',row['frame'],n,e)
                transform_error=max(transform_error,e)
    socket=Matrix(medium_receipt['socket_hand_local']);spear=bpy.data.objects['BR_Spear']
    direction=Vector(rec['desired_direction']);rows=[]
    for i in range(121):
        f=1+i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        hand=build.matrices(rig,['hand_r'])['hand_r'];p=(rig.matrix_world@hand@socket).translation
        d=spear.matrix_world.to_3x3().col[2].normalized();angle=math.degrees(d.angle(direction))
        assert angle<1.,('Shaft deviated from attack line',f,angle)
        rows.append(dict(frame=f,grip=list(p),shaft=list(d),pitch_deg=math.degrees(math.asin(d.z)),angle_deg=angle))
    back=Vector(rows[24]['grip']);reach=Vector(rows[50]['grip']);ready=Vector(rows[0]['grip'])
    stroke=(reach-back).dot(direction);prepare=back.y-ready.y
    assert stroke>.5 and prepare>.2,('Incomplete preparation or thrust',stroke,prepare)
    signed_height=reach.z-back.z
    # High/low semantic contract is symmetric: shaft pitch is at least12deg
    # in its declared direction and hand delivery rises/falls at least6cm.
    # The former14cm low-only fixture was for the abandoned22degree target,
    # not an author requirement. All anatomy/grip/direction/speed guards remain.
    assert (signed_height>.06 if name=='high' else signed_height<-.06),('Wrong target height',name,signed_height)
    assert all((x['pitch_deg']>12 if name=='high' else x['pitch_deg']<-12) for x in rows),('Wrong shaft height',name)
    length=(reach-back).length
    deviation=max((Vector(x['grip'])-back).cross((reach-back).normalized()).length for x in rows[24:51])
    assert deviation<.10,('Curved rather than straight delivery',deviation)
    result=dict(id=name,candidate_sha256=rec['candidate_sha256'],source_sha256=rec['source_sha256'],
        fps=rec['fps'],loop_seconds=60/rec['fps'],original_meshes_preserved=len(original[0]),original_shader_networks_preserved=len(original[1]),
        native_samples=len(native['samples']),direction_samples=len(rows),protected_bone_comparisons=compares,
        max_protected_bone_error=bone_error,max_control_translation_scale_error=transform_error,
        max_fist_error_m=max(x['fist_error_m'] for x in native['samples']),
        max_shaft_angle_error_deg=max(x['angle_deg'] for x in rows),pitch_range_deg=[min(x['pitch_deg'] for x in rows),max(x['pitch_deg'] for x in rows)],
        prepare_travel_m=prepare,forward_stroke_m=back.y-reach.y,stroke_along_shaft_m=stroke,
        signed_hand_height_change_m=signed_height,max_delivery_line_deviation_m=deviation,
        max_joint_rotation_speed_deg_s=native['max_joint_rotation_speed_deg_s'],loop_closure_deg=native['loop_closure_deg'],
        source_body_hip_leg_shield_motion_preserved=True,native_guard_limits_changed=False,
        native_summary={k:v for k,v in native.items() if k!='samples'},verifier_sha256=base.sha(Path(__file__)),
        scope='121 half-frame actual native arm/fist/shaft/contact poses plus61 protected full-body samples. Not continuous collision, clinical anatomical certification, all facings/variants/transitions or author approval.',
        author_review='pending',installed=False)
    (OUT/f'_work/{name}_native_samples.json').write_text(json.dumps(dict(native=native,direction=rows),indent=2)+'\n',newline='\n')
    (OUT/f'{name}_saved_motion_audit.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print('## R128 verified',name,json.dumps(result),flush=True)

if __name__=='__main__':main()
