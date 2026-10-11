"""Separate sword-up alert loop using the source human idle's small body motion."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard,leg_pose,donor_samples,sample,delta
spec=importlib.util.spec_from_file_location('r20_walk_helpers',HERE.parent/'foot_walk_r18/build.py')
walk_helpers=importlib.util.module_from_spec(spec)
spec.loader.exec_module(walk_helpers)
foot_selection=walk_helpers.foot_selection

START,END,FPS,PERIOD=121,241,30,120
AUTHORED={P+n for n in MAP if n not in ('RightHand','LeftHand','LeftForeArm')}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--source-sha',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source)==a.source_sha==SOURCE_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    original,assets,limits=pose(rig),compact_assets(),prior.limits(rig)
    for action in bpy.data.actions:
        action.use_fake_user=True
    rig.animation_data_clear()
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    body=bpy.data.objects['Foot R1 | body']
    body.hide_viewport=False
    body.hide_set(False)
    sole_ids={s:foot_selection(body,[P+s+'Foot',P+s+'ToeBase']) for s in ('Left','Right')}
    gear=list(dict.fromkeys(SWORD+json.loads(scene['r9_shields'])['templar_heater']['objects']+
        ['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']))
    mounts,sockets,prop_keys={},{},{n:{} for n in gear}
    for n in gear:
        obj=bpy.data.objects[n]
        obj.hide_viewport=False
        obj.hide_set(False)
        bone='RightHand' if n in SWORD else 'LeftHand'
        mounts[n]=dict(bone=bone,matrix=[list(r) for r in fit.world(rig,rig.pose.bones[P+bone]).inverted()@obj.matrix_world])
        assert len(obj.constraints)==1
        c=obj.constraints[0]
        assert c.type=='CHILD_OF' and c.target==rig and c.subtarget==P+bone and c.influence==1
        sockets[n]=dict(name=c.name,bone=c.subtarget,inverse=[list(r) for r in c.inverse_matrix],basis=[list(r) for r in obj.matrix_basis])
        obj.animation_data_clear()
    donors=donor_samples(scene)
    restore(rig,original)
    guard=Guard(rig)
    guard.check()
    planted={s:dict(ankle=fit.position(rig,rig.pose.bones[P+s+'Foot']).copy(),
        q=fit.world(rig,rig.pose.bones[P+s+'Foot']).to_quaternion()) for s in ('Left','Right')}
    # Elbow flexion lifts the blade; the original wrist, fist and prop socket stay.
    upper=rig.pose.bones[P+'RightArm']
    fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(-10))@fit.world(rig,upper).to_quaternion())
    fore=rig.pose.bones[P+'RightForeArm']
    fore.rotation_quaternion=Quaternion(original[fore.name]['rotation'])@Quaternion(Vector((0,0,-1)),math.radians(72))
    left=rig.pose.bones[P+'LeftArm']
    fit.update()
    fit.set_rotation(rig,left,Quaternion(Vector((1,0,0)),math.radians(-30))@fit.world(rig,left).to_quaternion())
    rig.pose.bones[P+'Hips'].location+=pelvis_local_shift(rig,(0,0,-.16))
    fit.update()
    for side in ('Left','Right'):
        leg_pose(rig,side,planted[side]['ankle'],fit.position(rig,rig.pose.bones[P+side+'Leg'])+Vector((0,-.25,0)),planted[side]['q'])
    ready=pose(rig)
    ready_world={n:fit.world(rig,rig.pose.bones[P+n]).copy() for n in MAP}
    guard.check()
    keys,previous,rows={},{},[]
    for f in range(1,END+1):
        restore(rig,ready)
        u=0 if f<START else (f-START)/PERIOD
        row=sample(donors['Sword_Idle'],u*50)
        envelope=math.sin(math.pi*u)**2
        for n in ('Hips','Spine','Spine1','Spine2','Neck','Head','RightShoulder','LeftShoulder'):
            weight=(.55 if n.startswith('Spine') else .30)*envelope
            fit.set_rotation(rig,rig.pose.bones[P+n],delta(donors['Sword_Idle'][0][MAP[n]],row[MAP[n]],weight)@ready_world[n].to_quaternion())
        fit.update()
        for side in ('Left','Right'):
            leg_pose(rig,side,planted[side]['ankle'],fit.position(rig,rig.pose.bones[P+side+'Leg']),planted[side]['q'])
        metric=guard.check()
        for n,s in sockets.items():
            obj=bpy.data.objects[n]
            obj.matrix_basis=Matrix(s['basis'])
            obj.rotation_mode='QUATERNION'
            for path,value in (('location',obj.location),('rotation_quaternion',obj.rotation_quaternion),('scale',obj.scale)):
                put(prop_keys[n],path,value,f)
        for bone in rig.pose.bones:
            q=bone.rotation_quaternion.copy()
            if bone.name in AUTHORED and bone.name in previous:
                q.make_compatible(previous[bone.name])
            previous[bone.name]=q.copy()
            for path,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+path,value,f)
        rows.append(dict(frame=f,anatomy=metric,donor_frame=u*50))
    action=prior.ac.write_keys('Foot R20 | sword-up alert idle',rig,keys)
    for n,bank in prop_keys.items():
        prior.ac.write_keys('Foot R20 | original equipped socket | '+n,bpy.data.objects[n],bank)
    scene.frame_start,scene.frame_end,scene.render.fps=START,END,FPS
    frame(START)
    assert prior.limits(rig)==limits
    actual=compact_assets()
    assert all(actual[k].get(n)==v for k,bank in assets.items() for n,v in bank.items())
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(candidate=str(target),candidate_sha256=sha(target),source=str(a.source),source_sha256=a.source_sha,
        action=rig.animation_data.action.name,start=START,end=END,fps=FPS,period=PERIOD,duration=4,
        source_pose=original,carry_pose=ready,source_asset_hashes=assets,native_limits=limits,
        protected_counts={k:len(v) for k,v in assets.items()},mounts=mounts,socket_constraints=sockets,sole_ids=sole_ids,samples=rows,
        donor=dict(path=str(DONOR),sha256=DONOR_SHA,action='Sword_Idle',range=[0,50],fps=30,target_seconds=4,
            limitation='Unshielded source; only restrained whole-body idle variation used. Native sword-up carry and supported shield fitted separately.'),
        limitations=['Alert loop only; entry/exit and attack joins remain separate.',
            'Native right-arm guard, not clinical ROM; all moving shield combinations unverified.',
            'Cloth contacts and periodic seam checked separately.'],author_status='PROPOSED'))
    print('R20 ALERT SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
