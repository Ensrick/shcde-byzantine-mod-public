"""Saved equipped gait evidence, separate body, floor, and cloth results."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frozen',action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    record = json.loads(a.source.with_name('bake.json' if a.frozen else 'build.json').read_text())
    build = json.loads(Path(record['body_build']).read_text()) if a.frozen else record
    assert sha(a.source) == record['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    frame(build['start'])
    actual = compact_assets()
    differences = [(k,n) for k,bank in build['source_asset_hashes'].items()
                   for n,v in bank.items() if actual[k].get(n)!=v]
    assert not differences, ('Original assets changed',differences)
    assert prior.limits(rig) == build['native_limits']
    for name,expected in build['socket_constraints'].items():
        obj = bpy.data.objects[name]
        obj.hide_viewport = False
        obj.hide_set(False)
        assert len(obj.constraints)==1
        c = obj.constraints[0]
        assert c.target==rig and c.name==expected['name'] and c.subtarget==expected['bone']
        assert c.influence==1 and [list(r) for r in c.inverse_matrix]==expected['inverse']
    body = bpy.data.objects['Foot R1 | body']
    body.hide_viewport = False
    body.hide_set(False)
    guard = Guard(rig)
    for n in guard.fixed:
        s=build['source_pose'][n]
        guard.fixed[n]=(tuple(s['rotation']),tuple(s['location']),tuple(s['scale']))
    guard.locations = {n:tuple(v['location']) for n,v in build['source_pose'].items()}
    guard.origin = Vector(build['source_pose'][P+'Hips']['location'])
    rows,anchors,previous = [],{},None
    max_mount,max_step,min_sole = 0,0,100
    for f in np.arange(build['start'],build['end']+.01,.5):
        frame(float(f))
        anatomy = guard.check()
        current = pose(rig)
        for name,values in current.items():
            if 'Hand' in name or name in (P+'LeftForeArm',P+'RightForeArm'):
                assert values==build['source_pose'][name], ('Original grasp/elbow changed',f,name)
        if previous:
            for name,value in current.items():
                deg = math.degrees(Quaternion(value['rotation']).rotation_difference(
                    Quaternion(previous[name]['rotation'])).angle)
                max_step=max(max_step,min(deg,360-deg))
        previous=current
        for name,m in build['mounts'].items():
            matrix = fit.world(rig,rig.pose.bones[P+m['bone']]).inverted()@bpy.data.objects[name].matrix_world
            max_mount=max(max_mount,float(np.max(np.abs(np.array(matrix)-np.array(m['matrix'])))))
        connected = {}
        for side in ('Left','Right'):
            for label,parts in (('arm',('Arm','ForeArm','Hand')),('leg',('UpLeg','Leg','Foot'))):
                up,lo,end=[rig.pose.bones[P+side+x] for x in parts]
                connected[side+label]=max((up.tail-lo.head).length,(lo.tail-end.head).length)
        assert max(connected.values())<2e-5
        points,_=fit.evaluated(body)
        soles = {s:min(points[i].z for i in ids) for s,ids in build['sole_ids'].items()}
        min_sole=min(min_sole,*soles.values())
        rows.append(dict(frame=float(f),anatomy=anatomy,connections=connected,soles=soles,
            ankles={s:list(fit.position(rig,rig.pose.bones[P+s+'Foot'])) for s in ('Left','Right')}))
        if f in (121,161,201,241):
            anchors[int(f)]={b.name:np.array(fit.world(rig,b)) for b in rig.pose.bones}
    seam=max(float(np.max(np.abs(v-anchors[121][n])))
             for f,bank in anchors.items() for n,v in bank.items())
    frame(121)
    negatives=[]
    for bone,axis,degrees in [('RightHand',(0,1,0),120),('RightForeArm',(1,0,0),60)]:
        target=rig.pose.bones[P+bone]
        before=tuple(target.rotation_quaternion)
        try:
            guard.attempt(lambda:setattr(target,'rotation_quaternion',target.rotation_quaternion@
                Quaternion(Vector(axis),math.radians(degrees))))
            raise AssertionError('Unsafe mutation accepted')
        except (ValueError,AssertionError) as error:
            assert 'Unsafe mutation accepted' not in str(error)
            assert tuple(target.rotation_quaternion)==before
            negatives.append(dict(bone=bone,rejected=True,exact_rollback=True,reason=str(error)))
    geometry=[]
    phases=sorted(set(range(121,162,4))|{181,201,221,241})
    for f in phases:
        frame(f)
        surfaces={n:fit.evaluated(bpy.data.objects[obj]) for n,obj in
            [('body','Foot R1 | body'),('helmet','Helmet'),('shield','R9 board | templar_heater')]}
        glove=prior.regions.selection(body,['RightHand','RightHandThumb','RightHandIndex',
            'RightHandMiddle','RightHandRing','RightHandPinky'],.35)
        fore=prior.regions.selection(body,['RightForeArm'],.55)
        torso=prior.regions.selection(body,['Spine'],.55)
        left_fore=prior.regions.selection(body,['LeftForeArm'],.55)
        assert glove[2]['vertices']>20 and fore[2]['vertices']>20 and left_fore[2]['vertices']>20 and torso[2]['vertices']>50
        metals={}
        for n in SWORD:
            if n.endswith('Hild_low'):
                continue
            mesh=fit.evaluated(bpy.data.objects[n])
            metals[n]={role:len(fit.crossings(*mesh,*surface)) for role,surface in surfaces.items()}
            metals[n]['glove']=len(fit.crossings(*mesh,*glove[:2]))
        row=dict(frame=f,sword=metals,shield_body=len(fit.crossings(*surfaces['shield'],*surfaces['body'])),
            shield_helmet=len(fit.crossings(*surfaces['shield'],*surfaces['helmet'])),
            forearm_torso=len(fit.crossings(*fore[:2],*torso[:2])),
            left_forearm_torso=len(fit.crossings(*left_fore[:2],*torso[:2])),
            blade_min_z=min(v.z for v in fit.evaluated(bpy.data.objects[SWORD[0]])[0]),
            selections=[glove[2],fore[2],left_fore[2],torso[2]])
        if a.frozen:
            arms={s:prior.regions.selection(body,[s+'Arm',s+'ForeArm'],.35) for s in ('Left','Right')}
            row['cloth']={g['role']:dict(body=len(fit.crossings(*fit.evaluated(bpy.data.objects[g['display']]),*surfaces['body'])),
                arms={s:len(fit.crossings(*fit.evaluated(bpy.data.objects[g['display']]),*arm[:2])) for s,arm in arms.items()})
                for g in record['garments']}
        geometry.append(row)
        print('R18 EQUIPPED PHASE',f,flush=True)
    equipment_clear=not any(r['shield_body'] or r['shield_helmet'] or r['forearm_torso'] or r['left_forearm_torso'] or r['blade_min_z']<0 or
        any(v for obj in r['sword'].values() for v in obj.values()) for r in geometry)
    cloth_clear=None if not a.frozen else not any(c['body'] or any(c['arms'].values())
        for r in geometry for c in r['cloth'].values())
    enabled=[(o.name,m.name) for o in scene.objects for m in o.modifiers
             if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    report=dict(candidate_sha256=sha(a.source),source_assets_preserved=True,protected_counts=build['protected_counts'],
        native_limits_preserved=True,joint_samples=rows,geometry_samples=geometry,
        maximum_mount_matrix_error=max_mount,maximum_half_frame_degrees=max_step,
        minimum_sole_z=min_sole,body_loop_world_matrix_error=seam,negative_tests=negatives,
        body_equipment_clear=equipment_clear,cloth_contact_clear=cloth_clear,enabled_physics=enabled,
        limitations=['Right native guard only; both chains connected, not clinical leg/left-arm ROM.',
            'In-place support requires runtime root travel; fixed-world foot planting not claimed.',
            '15 equipped phases are sampled triangle tests, not exhaustive containment/strap clearance.',
            'Fractional boot sampling bound -0.003 native units; not calibrated footwear penetration tolerance.',
            'Full shield/colour combinations and actual runtime animation routing unverified.'],author_status='PROPOSED self-audit')
    dump(a.out,report)
    assert equipment_clear and max_mount<1e-4 and max_step<15 and seam<2e-6 and min_sole>-.003, dict(
        body_equipment_clear=equipment_clear,mount=max_mount,step=max_step,seam=seam,sole=min_sole,
        failed_phases=[dict(frame=x['frame'],blade_min_z=x['blade_min_z'],left_forearm_torso=x['left_forearm_torso'])
                       for x in geometry if x['blade_min_z']<0 or x['left_forearm_torso']])
    if a.frozen:
        assert not enabled
    print('R18 BODY/FLOOR',len(rows),'PASS; SEPARATE CLOTH',cloth_clear,flush=True)


if __name__=='__main__':
    main()
