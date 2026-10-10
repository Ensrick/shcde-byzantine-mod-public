"""Source-relative spine compensation on the intact complete mounted action.

R142 is immutable. The hips, horse and every non-spine local control are sampled
unchanged. Small counter-pitch is spread across three native spine joints; no
joint translations, detached mesh animation, limb solving or new finger poses.
"""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion

O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
P=R/'art/border_rider/review/spear_movement_transition_r142'
sys.path.insert(0,str(P))
import prepare_native as n
SPINE={'spine_01':.5,'spine_02':.3,'spine_03':.2}
COMPENSATION=.75

def gallop_weight(t):
    if t<.6 or t>=3.8:return 0.
    if t<1.4:return n.smooth((t-.6)/.8)
    if t<3.:return 1.
    return 1-n.smooth((t-3.)/.8)

def main():
    W.mkdir(exist_ok=True)
    receipt=json.loads((P/'entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    source=R/receipt['candidate'];assert n.sha(source)==receipt['candidate_sha256']
    dest=W/'Border_Rider_entry_gallop_stop_R143_Native.blend';assert not dest.exists()
    bpy.ops.wm.open_mainfile(filepath=str(source))
    sc=bpy.context.scene;rig=bpy.data.objects[n.RIG];horse=bpy.data.objects[n.HORSE]
    assert sc.frame_start==1 and sc.frame_end==145
    n.frame(1);before=n.protection.inventory();acts=n.geometry.actions()
    guard=n.fitting.Arm(rig,n.reference.SETUP,n.reference.SOCKET,n.reference.CAL)
    socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['BR_Spear'].matrix_world
    fingers={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
    assert len(fingers)==40 and all(rig.pose.bones[b].rotation_mode=='QUATERNION' for b in SPINE)
    lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r'),('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]}
    src=[]
    for f in np.arange(1,145.01,.5):
        n.frame(float(f))
        src.append({'frame':float(f),'rig':n.basis(rig),'horse':n.basis(horse),
            'world':{name:(rig.matrix_world@rig.pose.bones[name].matrix).copy() for name in ('pelvis','spine_03','Head')},
            'pelvis_pitch':(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_euler('XYZ').x})
    # A full existing 0.8-second gait cycle, not a generated sinusoid. Periodic
    # interpolation includes the exact equal next-cycle source endpoint.
    gait=[src[84+j]['pelvis_pitch'] for j in range(49)]
    # Center the asymmetric cycle between its measured extrema. This bounds
    # the complete counter-pitch to 4.73 degrees (2.37 at the largest joint),
    # rather than assuming the time-average lies midway between the extrema.
    mean=(min(gait[:-1])+max(gait[:-1]))/2;assert abs(gait[-1]-gait[0])<1e-5
    for a in bpy.data.actions:a.use_fake_user=True
    original_horse_action=horse.animation_data.action.name
    action=bpy.data.actions.new('R143_Balanced_Entry_Gallop_Stop_'+n.RIG)
    rig.animation_data.action=action
    modifications=[]
    for row in src:
        f=row['frame'];n.frame(f)
        for b in rig.pose.bones:b.matrix_basis=row['rig'][b.name]
        bpy.context.view_layer.update()
        t=(f-1)/30;g=gallop_weight(t);phase=((t-1.4)*30)%24
        v=phase*2;i=min(47,int(v));u=v-i
        pitch=gait[i]*(1-u)+gait[i+1]*u
        compensation=-COMPENSATION*(pitch-mean)*g
        assert abs(math.degrees(compensation))<5.1
        corrections={}
        for name,weight in SPINE.items():
            b=rig.pose.bones[name];old=b.rotation_quaternion.copy()
            # Convert the exact world lateral pitch axis to this bone's current
            # local frame, then rotate around its own head. Preserve native
            # basis translation/scale and update the full child chain normally.
            local_axis=(rig.matrix_world@b.matrix).to_quaternion().inverted()@Vector((1,0,0))
            b.rotation_quaternion=old@Quaternion(local_axis,compensation*weight)
            bpy.context.view_layer.update()
            corrections[name]=math.degrees(old.rotation_difference(b.rotation_quaternion).angle)
        for b in rig.pose.bones:
            for prop in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):
                b.keyframe_insert(prop,frame=f)
        modifications.append({'frame':f,'gallop_weight':g,'counter_pitch_deg':math.degrees(compensation),'joint_delta_deg':corrections})
    for fc in action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    sc.frame_start=1;sc.frame_end=145;sc.render.fps=30;sc.render.fps_base=1;n.frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    digest=n.sha(dest)
    # Reopen the serialized candidate. Validate the actual stored full action,
    # not just the in-memory construction or a few key poses.
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    rig=bpy.data.objects[n.RIG];horse=bpy.data.objects[n.HORSE]
    checks=[];measure={'before':[],'after':[]};last=None;max_step=0.
    assert horse.animation_data.action.name==original_horse_action
    for row in src:
        f=row['frame'];n.frame(f);n.jab.r.controls.validate_structure(rig,n.reference.SETUP)
        x=n.jab.controls_vector(rig,n.reference.SETUP)
        assert np.all(x>=guard.lo-1e-4) and np.all(x<=guard.hi+1e-4)
        unchanged=max(float(np.abs(np.asarray(b.matrix_basis)-np.asarray(row['rig'][b.name])).max()) for b in rig.pose.bones if b.name not in SPINE)
        herror=max(float(np.abs(np.asarray(b.matrix_basis)-np.asarray(row['horse'][b.name])).max()) for b in horse.pose.bones)
        locscale=max(max(float(np.abs(np.asarray(rig.pose.bones[name].matrix_basis.decompose()[i])-np.asarray(row['rig'][name].decompose()[i])).max()) for i in (0,2)) for name in SPINE)
        finger=max(float(np.abs(np.asarray(rig.pose.bones[name].matrix_basis)-np.asarray(m)).max()) for name,m in fingers.items())
        spear=bpy.data.objects['BR_Spear'];mount=float(np.abs(np.asarray(spear.matrix_world)-np.asarray((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@socket)).max())
        limb=max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-l) for (a,b),l in lengths.items())
        pelvis=float(np.abs(np.asarray(rig.matrix_world@rig.pose.bones['pelvis'].matrix)-np.asarray(row['world']['pelvis'])).max())
        assert max(unchanged,herror,locscale,finger,mount,limb,pelvis)<5e-6,(f,'protected-source invariant',unchanged,herror,locscale,finger,mount,limb,pelvis)
        st=n.geometry.tree(spear)
        contacts={name:len(st.overlap(n.geometry.tree(bpy.data.objects[name]))) for name in ('Warrior_Part_Upper_R44_Live','Kenchoo_Body_CC0_Gaits_PROOF','R133_VikingShieldWood','BR_Quiver')}
        assert not any(contacts.values()),(f,'spear surface crossing',contacts)
        pose={name:rig.pose.bones[name].matrix.to_quaternion() for name in (*SPINE,'Head')}
        step=max(math.degrees(pose[name].rotation_difference(last[name]).angle) for name in pose) if last else 0.
        max_step=max(max_step,step);last=pose
        if 43<=f<91:
            for kind in measure:
                mats=row['world'] if kind=='before' else {name:rig.matrix_world@rig.pose.bones[name].matrix for name in ('spine_03','Head')}
                measure[kind].append({name:math.degrees(mats[name].to_euler('XYZ').x) for name in ('spine_03','Head')})
        checks.append({'frame':f,'non_spine_basis_error':unchanged,'horse_basis_error':herror,'spine_location_scale_error':locscale,'finger_max_abs':finger,'palm_mount_max_abs':mount,'limb_length_error_m':limb,'pelvis_world_error':pelvis,'spear_surface_crossings':contacts,'half_frame_upper_body_step_deg':step})
    assert n.protection.inventory()==before,'Original model/UV/weights/materials/rig changed'
    now=n.geometry.actions();assert all(now.get(name)==h for name,h in acts.items()),'Original action changed'
    metrics={}
    for name in ('spine_03','Head'):
        ranges={kind:float(np.ptp([row[name] for row in values])) for kind,values in measure.items()}
        metrics[name]={'before_pitch_range_deg':ranges['before'],'after_pitch_range_deg':ranges['after'],'reduction_percent':100*(1-ranges['after']/ranges['before'])}
    report={'schema':'border-rider-balanced-native-motion/1','candidate':dest.relative_to(R).as_posix(),'candidate_sha256':digest,
        'source':receipt['candidate'],'source_sha256':receipt['candidate_sha256'],'source_receipt_sha256':n.sha(P/'entry_gallop_stop_native_receipt.json'),
        'frame_range':[1,145],'fps':30,'duration_s':4.8,'spine_weights':SPINE,'compensation_fraction':COMPENSATION,
        'reference_pitch_deg':math.degrees(mean),'reference_method':'midpoint of measured gait extrema; bounded symmetric compensation','source_time_average_pitch_deg':math.degrees(float(np.mean(gait[:-1]))),'modifications':modifications,'metrics':metrics,'checks':checks,
        'max_half_frame_upper_body_step_deg':max_step,'original_native_actions_preserved':len(acts),'horse_action_unchanged':original_horse_action,
        'original_model_weights_uv_materials_preserved':True,'native_limits_preserved':True,'original_fingers':40,
        'cloth':'fresh bake pending','author_review':'pending','installed':False}
    (O/'entry_gallop_stop_native_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    assert n.sha(source)==receipt['candidate_sha256'] and n.sha(dest)==digest
    print('## R143 BALANCE',json.dumps(metrics),'289 whole/half checks; model and full horse preserved',flush=True)

if __name__=='__main__':main()
