"""Retarget the actual Icon arm directions and body, without an endpoint search."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard, leg_pose
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'foot_byzantine_attacks_r28'))
from port_overhead import protected_signature

SOURCE=Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-mantle-head-r23-20261011/alert_m/inspection_frozen.blend')
SOURCE_SHA='1f7692b15fe2bc9f49f6755587a0bfce6f2c3b782eed5555b75da47d1ebd2f7b'
DONOR_SHA='537de8c1f5581c2e19ffbd500c8bac4cb87b7c59c168ecd79c2d4c8605ac3a34'
START,END,FPS=121,193,30
BODY={n:MAP[n] for n in ('Hips','Spine','Spine1','Spine2','Neck','Head','RightShoulder','LeftShoulder')}

def arm_pose(rig,guard,row):
    u=(row['lowerarm_r'].translation-row['upperarm_r'].translation).normalized()
    v=(row['hand_r'].translation-row['lowerarm_r'].translation).normalized()
    normal=u.cross(v).normalized()
    assert normal.length>.99
    upper=(native.frame(normal,u)@guard.calibration['upper_calibration']).to_quaternion()
    lower=(native.frame(normal,v)@guard.calibration['lower_calibration']).to_quaternion()
    fit.set_rotation(rig,rig.pose.bones[P+'RightArm'],upper)
    fit.set_rotation(rig,rig.pose.bones[P+'RightForeArm'],lower)
    fit.update()
    actual_u=(fit.position(rig,rig.pose.bones[P+'RightForeArm'])-fit.position(rig,rig.pose.bones[P+'RightArm'])).normalized()
    actual_v=(fit.position(rig,rig.pose.bones[P+'RightHand'])-fit.position(rig,rig.pose.bones[P+'RightForeArm'])).normalized()
    error=max((actual_u-u).length,(actual_v-v).length)
    assert error<2e-5
    return error

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    ref=json.loads(a.reference.read_text())
    assert ref['sha256']==DONOR_SHA and ref['frames']==[85,157]
    assert ref['action']=='IB_R94_Thrust_Approved_R48_Alert' and len(ref['rows'])==289
    assert sha(Path(ref['source']))==DONOR_SHA and sha(SOURCE)==SOURCE_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(START)
    original=pose(rig)
    limits=prior.limits(rig)
    assets=protected_signature(rig)
    world={b.name:fit.world(rig,b).copy() for b in rig.pose.bones}
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    for action in bpy.data.actions:
        action.use_fake_user=True
    rig.animation_data_clear()
    restore(rig,original)
    guard=Guard(rig)
    guard.check()
    rows=[{n:Matrix(v) for n,v in r['bones'].items()} for r in ref['rows']]
    first=rows[0]
    leg_ratio=sum(rig.data.bones[P+'Right'+n].length for n in ('UpLeg','Leg'))/sum(ref['bones'][n]['length'] for n in ('thigh_r','calf_r'))
    gear=list(dict.fromkeys(SWORD+json.loads(scene['r9_shields'])['templar_heater']['objects']+
        ['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']))
    mounts,sockets={},{}
    for name in gear:
        o=bpy.data.objects[name]
        o.hide_viewport=False
        o.hide_set(False)
        c=o.constraints[0]
        bone='RightHand' if name in SWORD else 'LeftHand'
        assert len(o.constraints)==1 and c.type=='CHILD_OF' and c.target==rig and c.subtarget==P+bone and c.influence==1
        mounts[name]=dict(bone=bone,matrix=[list(r) for r in world[P+bone].inverted()@o.matrix_world])
        sockets[name]=dict(name=c.name,bone=c.subtarget,inverse=[list(r) for r in c.inverse_matrix],basis=[list(r) for r in o.matrix_basis])
        o.animation_data_clear()
    arm_pose(rig,guard,first)
    guard.check()
    ready=pose(rig)
    keys,props,previous,records={}, {n:{} for n in gear},{},[]
    for phase in np.r_[1.,120.5,np.arange(START,END+.001,.25),241.]:
        phase=float(phase)
        index=round(max(0,min(END-START,phase-START))*4)
        row=rows[index]
        restore(rig,original)
        for n,source in BODY.items():
            delta=row[source].to_quaternion()@first[source].to_quaternion().inverted()
            fit.set_rotation(rig,rig.pose.bones[P+n],delta@world[P+n].to_quaternion())
        shift=(row['pelvis'].translation-first['pelvis'].translation)*leg_ratio
        rig.pose.bones[P+'Hips'].location=Vector(original[P+'Hips']['location'])+pelvis_local_shift(rig,shift)
        fit.update()
        try:
            arm_error=arm_pose(rig,guard,row)
            for side,suffix in (('Right','r'),('Left','l')):
                target=world[P+side+'Foot'].translation+(row['foot_'+suffix].translation-first['foot_'+suffix].translation)*leg_ratio
                q=row['foot_'+suffix].to_quaternion()@first['foot_'+suffix].to_quaternion().inverted()@world[P+side+'Foot'].to_quaternion()
                guide=world[P+side+'Leg'].translation+shift+Vector((0,-.4,0))
                leg_pose(rig,side,target,guide,q)
            anatomy=guard.check()
        except Exception as error:
            dump(a.out/'rejected.json',dict(frame=phase,donor_frame=85+index/4,error=str(error),pose=pose(rig)))
            bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'rejected.blend'),compress=True)
            raise
        for name,record in sockets.items():
            o=bpy.data.objects[name]
            o.matrix_basis=Matrix(record['basis'])
            o.rotation_mode='QUATERNION'
            for path,value in (('location',o.location),('rotation_quaternion',o.rotation_quaternion),('scale',o.scale)):
                put(props[name],path,value,phase)
        for b in rig.pose.bones:
            q=np.asarray(b.rotation_quaternion,dtype=np.float64)
            if b.name in previous and q@previous[b.name]<0:
                q=-q
            previous[b.name]=q.copy()
            for path,value in (('rotation_quaternion',q),('location',b.location),('scale',b.scale)):
                put(keys,f'pose.bones["{b.name}"].'+path,value,phase)
        records.append(dict(frame=phase,donor_frame=85+index/4,arm_direction_vector_error=arm_error,anatomy=anatomy))
        if phase%20==0:
            print('R29 ICON BODY',phase,85+index/4,flush=True)
    action=prior.ac.write_keys('Foot R29 | Icon Bearer thrust | original grip trial',rig,keys)
    for name,bank in props.items():
        prior.ac.write_keys('Foot R29 | preserved socket | '+name,bpy.data.objects[name],bank)
    scene.frame_start,scene.frame_end,scene.render.fps=START,END,FPS
    frame(START)
    assert prior.limits(rig)==limits and protected_signature(rig)==assets
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(candidate=str(target),candidate_sha256=sha(target),source=str(SOURCE),source_sha256=SOURCE_SHA,
        action=action.name,start=START,end=END,fps=FPS,source_pose=original,ready_pose=ready,native_limits=limits,
        mounts=mounts,socket_constraints=sockets,protected_signature=assets,leg_ratio=leg_ratio,
        donor_reference=str(a.reference),donor_reference_sha256=sha(a.reference),donor_sha256=DONOR_SHA,
        samples=records,author_status='BODY-ONLY TRIAL; grip decision and author motion verdict pending',
        limitations=['Right upper/forearm world directions follow actual Icon source, using native lengths and hinge calibration; no hand-target projection.',
            'Existing wrist/grip fixed: blade alignment differs from Icon; this is not a successful complete weapon-motion transfer.',
            'Action guard uses source arm directions; common ready connectors remain open. Left shield support/forearm stay native rather than copying the banner hold.',
            'Cloth hidden and unbaked, no sprite/runtime/install.']))
    print('R29 BODY SAVED',sha(target),flush=True)

if __name__=='__main__':
    main()
